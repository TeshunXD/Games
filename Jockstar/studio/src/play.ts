import { randomBytes } from 'node:crypto';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { JgameReader } from './format-read.ts';

const TYPES: Record<string, string> = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', wav: 'audio/wav', mp3: 'audio/mpeg' };
/** The same limits the player sets: scripts and data from the package only, no network. */
export const PLAY_CSP = "default-src 'self' data: blob: 'unsafe-inline' 'unsafe-eval'; connect-src 'self' data: blob:; frame-ancestors 'none'";

// Stands in for the player's side of the bridge (CONTRACTS section 6). Saves stay in this browser.
const BRIDGE = `(() => {
  const store = JSON.parse(localStorage.getItem('jockstar-test') || '{"achievements":{},"saves":{}}');
  const listeners = [], log = window.jockstarTestLog = [];
  let goals = {};
  const ready = fetch('jockstar/config.json').then(r => r.json()).then(c => { for (const a of c.achievements) goals[a.id] = a; });
  const keep = () => localStorage.setItem('jockstar-test', JSON.stringify(store));
  const toast = (title, text) => {
    const el = document.createElement('div');
    el.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:9;padding:10px 14px;background:#1B2027;border-left:3px solid #FFB72B;color:#F2F4F7;font:13px sans-serif';
    el.append(Object.assign(document.createElement('b'), { textContent: title }), document.createElement('br'), text);
    document.body.append(el);
    setTimeout(() => el.remove(), 4000);
  };
  const set = (id, progress, unlock) => {
    const goal = goals[id];
    if (!goal) throw new Error('Unknown achievement ' + id);
    const a = store.achievements[id] ||= { id, progress: 0, unlocked: false };
    a.progress = Math.max(a.progress, Math.min(progress, goal.maxProgress));
    if (!a.unlocked && (unlock || a.progress >= goal.maxProgress)) { a.unlocked = true; a.progress = goal.maxProgress; toast('Achievement unlocked', goal.name); }
    keep();
    return a;
  };
  const ops = {
    init: () => ({ player: { id: 'studio-test', displayName: 'Studio Tester' }, language: navigator.language, achievements: Object.values(store.achievements), saves: store.saves }),
    unlock: a => set(a.id, 0, true), progress: a => set(a.id, a.value, false),
    save: a => { store.saves[a.key] = a.value; keep(); }, clearSave: a => { delete store.saves[a.key]; keep(); }, presence: () => {},
  };
  window.chrome = window.chrome || {};
  window.chrome.webview = {
    addEventListener: (type, fn) => type === 'message' && listeners.push(fn),
    postMessage: async m => {
      log.push(m);
      await ready;
      let reply;
      try { reply = { v: 1, id: m.id, ok: true, result: ops[m.op](m.args) || null }; } catch (e) { reply = { v: 1, id: m.id, ok: false, error: { code: 'bad_request', message: e.message } }; }
      listeners.forEach(fn => fn({ data: reply }));
    },
  };
})();`;

/** Serves a built package on a random loopback port behind a random path, decrypting files as they are requested. */
export async function playPackage(packageFile: string, contentKey: Buffer): Promise<{ url: string; server: Server; close: () => void }> {
  const reader = new JgameReader(packageFile, contentKey);
  const token = randomBytes(16).toString('hex');
  const server = createServer((req, res) => {
    const port = (server.address() as AddressInfo).port;
    const path = decodeURIComponent((req.url ?? '').split('?')[0]);
    if (req.method !== 'GET' || req.headers.host !== `127.0.0.1:${port}` || !path.startsWith(`/${token}/`)) { res.writeHead(404).end(); return; }
    const name = path.slice(token.length + 2) || 'index.html';
    if (!reader.entries.has(name)) { res.writeHead(404).end(); return; }
    let body = reader.read(name);
    if (name === 'index.html') body = Buffer.from(body.toString('utf8').replace('<head>', () => `<head><script>${BRIDGE}</script>`));
    res.writeHead(200, { 'content-type': TYPES[name.split('.').pop()!] ?? 'application/octet-stream', 'content-length': body.length, 'cache-control': 'no-store', 'content-security-policy': PLAY_CSP, 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer' });
    res.end(body);
  });
  await new Promise<void>(done => server.listen(0, '127.0.0.1', done));
  server.unref();
  return { url: `http://127.0.0.1:${(server.address() as AddressInfo).port}/${token}/index.html`, server, close: () => { server.close(); server.closeAllConnections(); reader.close(); } };
}
