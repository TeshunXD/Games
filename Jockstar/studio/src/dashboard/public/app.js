const app = document.getElementById('app');
let state = null;
let dirty = false;

/** Makes an element. Properties starting with "on" are listeners. */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props ?? {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k in el && k !== 'list') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  return put(el, ...children);
}
const real = children => children.flat(3).filter(c => c !== null && c !== undefined && c !== false);
/** Like append and replaceChildren, but takes lists and skips empty values. */
function put(el, ...children) { el.append(...real(children)); return el; }
function refill(el, ...children) { el.replaceChildren(...real(children)); return el; }
function toast(text, isBad = false) {
  document.getElementById('toast')?.remove();
  const el = h('div', { id: 'toast', class: isBad ? 'bad' : '', role: 'status' }, text);
  document.body.append(el);
  setTimeout(() => el.remove(), isBad ? 8000 : 3500);
}
async function call(method, path, body, type) {
  const raw = body instanceof Blob;
  const res = await fetch(path, { method, body: body === undefined ? undefined : raw ? body : JSON.stringify(body), headers: body === undefined ? {} : { 'content-type': type ?? (raw ? 'application/octet-stream' : 'application/json') } });
  const value = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
  if (!res.ok) throw new Error(value.error);
  return value;
}
/** Runs a click handler: the button is off while it works, and errors show up as a message. */
const run = fn => async e => {
  e?.preventDefault?.();
  const button = e?.submitter ?? (e?.currentTarget?.tagName === 'BUTTON' ? e.currentTarget : null);
  if (button) button.disabled = true;
  try { await fn(e); } catch (err) { toast(err.message, true); } finally { if (button) button.disabled = false; }
};
async function stream(path, body, log) {
  const res = await fetch(path, { method: 'POST', body: JSON.stringify(body ?? {}), headers: { 'content-type': 'application/json' } });
  if (!res.ok) throw new Error((await res.json()).error);
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let rest = '', done;
  for (;;) {
    const { value, done: end } = await reader.read();
    if (end) break;
    const lines = (rest + value).split('\n');
    rest = lines.pop();
    for (const l of lines) {
      const m = JSON.parse(l);
      if (m.log) log.append(`${m.log}\n`);
      if (m.error) { log.append(h('span', { class: 'err' }, `${m.error}\n`)); throw new Error(m.error); }
      if (m.done) done = m.done;
      log.scrollTop = log.scrollHeight;
    }
  }
  return done;
}
const field = (label, input, size = '') => h('label', { class: `field ${size}` }, h('span', {}, label), input);
const pick = (accept, label, use, cls = 'button') => h('label', { class: cls, tabIndex: 0, onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') e.currentTarget.click(); } }, label, h('input', { type: 'file', accept, onchange: run(async e => { const f = e.target.files[0]; e.target.value = ''; if (f) await use(f); }) }));
const date = iso => (iso ? new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : '');
const megabytes = n => `${(n / 1e6).toFixed(1)} MB`;
const localInput = iso => { const d = new Date(iso ?? Date.now()); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16); };
const fileUrl = (g, path) => `/api/games/${g.data.id}/file?path=${encodeURIComponent(path)}&v=${Date.now()}`;
const select = (options, value, props = {}) => h('select', { ...props }, options.map(([v, l]) => h('option', { value: v, selected: v === value }, l)));

function dialog(title, content, buttons, big = false) {
  const box = h('dialog', { class: big ? 'big' : '', onclose: () => box.remove() });
  box.append(h('form', { method: 'dialog', onsubmit: run(async e => { await buttons.submit(e); box.close(); }) }, h('h1', {}, title), content, h('div', { class: 'row end' }, h('button', { type: 'button', onclick: () => box.close() }, 'Cancel'), h('button', { class: 'primary' }, buttons.label))));
  document.body.append(box);
  box.showModal();
  return box;
}

const route = () => location.hash.slice(2).split('/').filter(Boolean);
addEventListener('hashchange', () => { dirty = false; render(); });
addEventListener('beforeunload', e => { if (dirty) e.preventDefault(); });

function header() {
  const u = state.user;
  return h('header', {}, h('img', { src: '/logo.svg', alt: '' }), h('b', {}, 'Jockstar Studio'), h('span', { class: 'space' }),
    h('span', { class: `tag ${state.keys.state === 'ready' ? 'ok' : 'warn'}` }, { ready: 'Signing keys ready', missing: 'No signing keys', locked: 'Signing keys locked', broken: 'Signing keys damaged' }[state.keys.state]),
    u ? [h('span', { class: 'dim' }, `${u.displayName} on ${new URL(state.server).host}`), h('button', { class: 'small', onclick: run(async () => { state = await call('POST', '/api/logout', {}); render(); }) }, 'Sign out')] : h('span', { class: 'dim' }, 'Not signed in'));
}
function sidebar() {
  const [area, id] = route();
  const link = (href, on, ...c) => h('a', { href, class: on ? 'on' : '' }, ...c);
  return h('nav', {}, h('h2', {}, 'Games', h('button', { class: 'small', onclick: newGame }, 'New')),
    state.games.map(g => link(`#/game/${g.data.id}`, area === 'game' && id === g.data.id, g.data.art.icon ? h('img', { src: fileUrl(g, g.data.art.icon), alt: '' }) : h('span', { class: 'ph' }), g.data.title)),
    state.games.length ? null : h('p', { class: 'dim', style: 'padding:0 12px' }, 'No games yet'),
    h('h2', {}, 'Publishing'), link('#/news', area === 'news', 'News'), link('#/launcher', area === 'launcher', 'Launcher update'), link('#/keys', area === 'keys', 'Server and keys'));
}
async function render() {
  const [area, id, tab] = route();
  const game = area === 'game' ? state.games.find(g => g.data.id === id) : null;
  if (!area && state.games[0]) { location.hash = `#/game/${state.games[0].data.id}`; return; }
  const main = h('main', {});
  app.replaceChildren(header(), sidebar(), main);
  try {
    if (game) await gamePage(main, game, tab ?? 'details');
    else if (area === 'news') await newsPage(main);
    else if (area === 'launcher') launcherPage(main);
    else if (area === 'keys') keysPage(main);
    else put(main, h('h1', {}, 'No games yet'), h('p', { class: 'dim' }, `Games are folders in ${state.root}.`), h('button', { class: 'primary', onclick: newGame }, 'New game'));
  } catch (e) { put(main, h('div', { class: 'note bad' }, e.message)); }
}
const needServer = main => (state.user ? false : (put(main, h('p', {}, 'This needs a server.'), h('a', { class: 'button', href: '#/keys' }, 'Sign in')), true));

function newGame() {
  const title = h('input', { required: true, maxLength: 80, autofocus: true, oninput: () => { if (!id.dataset.own) id.value = title.value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40); } });
  const id = h('input', { required: true, pattern: '[a-z0-9\\-]{3,40}', class: 'mono', oninput: () => { id.dataset.own = '1'; } });
  dialog('New game', h('div', { class: 'form' }, field('Title', title, 'wide'), field('Game ID, permanent', id, 'wide')), { label: 'Create', submit: async () => { state = await call('POST', '/api/games', { id: id.value, title: title.value }); location.hash = `#/game/${id.value}`; } });
}

const TABS = [['details', 'Store page'], ['art', 'Art'], ['achievements', 'Achievements'], ['project', 'Project'], ['builds', 'Builds'], ['codes', 'Redeem codes']];
async function gamePage(main, game, tab) {
  put(main, h('div', { class: 'head' }, h('h1', {}, game.data.title), h('span', { class: 'dim mono' }, game.data.id), h('span', { class: 'tag' }, { comingSoon: 'Coming soon', released: 'Released', beta: 'Beta' }[game.data.status])),
    h('div', { class: 'tabs' }, TABS.map(([k, l]) => h('a', { href: `#/game/${game.data.id}/${k}`, class: tab === k ? 'on' : '' }, l))));
  await { details: detailsTab, art: artTab, achievements: achievementsTab, project: projectTab, builds: buildsTab, codes: codesTab }[tab]?.(main, game);
}
async function saveData(game, data, message = 'Saved') {
  state = await call('PUT', `/api/games/${game.data.id}`, data);
  dirty = false;
  toast(message);
}
function detailsTab(main, game) {
  const g = structuredClone(game.data), touch = () => { dirty = true; };
  const text = (k, o = g, props = {}) => h('input', { value: o[k] ?? '', oninput: e => { o[k] = e.target.value; touch(); }, ...props });
  const list = k => h('input', { value: g[k].join(', '), oninput: e => { g[k] = e.target.value.split(',').map(s => s.trim()).filter(Boolean); touch(); } });
  const check = (label, get, set) => h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: get(), onchange: e => { set(e.target.checked); touch(); } }), label);
  const log = h('div', { class: 'log mono', hidden: true });
  put(main, h('form', { onsubmit: run(async () => { await saveData(game, g); render(); }) }, h('div', { class: 'form' },
    field('Title', text('title', g, { required: true, maxLength: 80 }), 'half'), field('Slug', text('slug', g, { class: 'mono', pattern: '[a-z0-9\\-]{3,40}' }), 'half'),
    field('Tagline', text('tagline', g, { maxLength: 200 }), 'wide'),
    field('Description', h('textarea', { rows: 10, value: g.description, oninput: e => { g.description = e.target.value; touch(); } }), 'wide'),
    field('Status', select([['comingSoon', 'Coming soon'], ['beta', 'Beta'], ['released', 'Released']], g.status, { onchange: e => { g.status = e.target.value; touch(); } })),
    field('Release date', h('input', { type: 'date', value: (g.releaseDate ?? '').slice(0, 10), oninput: e => { g.releaseDate = e.target.value || null; touch(); } })), field('Genres, with commas', list('genres')),
    field('Windows', text('os', g.requirements)), field('Processor', text('cpu', g.requirements)), h('div', { class: 'row' }, h('div', { style: 'flex:1' }, field('Memory', text('memory', g.requirements))), h('div', { style: 'flex:1' }, field('Storage', text('storage', g.requirements)))),
    h('div', { class: 'wide row', style: 'gap:18px' }, ['keyboard', 'mouse', 'gamepad'].map(k => check(k[0].toUpperCase() + k.slice(1), () => g.input.includes(k), on => { g.input = on ? [...g.input, k] : g.input.filter(x => x !== k); })), check('Free to claim', () => g.free, v => { g.free = v; }), check('Cloud saves', () => g.cloudSaves, v => { g.cloudSaves = v; }))),
  h('h3', {}, 'Player window'), h('div', { class: 'form' },
    field('Scaling', select([['preserve-ratio', 'Fit the window'], ['integer', 'Whole steps only'], ['stretch', 'Stretch']], g.runtime.resizeMode ?? 'preserve-ratio', { onchange: e => { g.runtime.resizeMode = e.target.value; touch(); } })),
    field('Start', select([['auto', 'Right away'], ['flag', 'After a click']], g.runtime.startMode ?? 'auto', { onchange: e => { g.runtime.startMode = e.target.value; touch(); } })),
    h('div', { class: 'row', style: 'gap:18px;align-self:end;min-height:28px' }, check('Start in fullscreen', () => !!g.runtime.fullscreenDefault, v => { g.runtime.fullscreenDefault = v; }), check('Gamepad', () => !!g.runtime.gamepad, v => { g.runtime.gamepad = v; }), check('Lock mouse', () => !!g.runtime.mouseLock, v => { g.runtime.mouseLock = v; }))),
  h('p', { class: 'dim' }, 'Stage size and frame rate always come from the project. Player window settings take effect with the next build.'),
  log, h('div', { class: 'row' }, h('button', { class: 'primary' }, 'Save'), h('button', { type: 'button', disabled: !state.user, title: state.user ? '' : 'Sign in first', onclick: run(async () => { await saveData(game, g); log.hidden = false; log.replaceChildren(); await stream(`/api/games/${game.data.id}/sync`, {}, log); toast('The store page is live'); }) }, 'Save and update the server'))));
}
function artTab(main, game) {
  const g = game.data;
  const upload = slot => async f => { state = await call('POST', `/api/games/${g.id}/art?slot=${encodeURIComponent(slot)}`, f); toast('Image saved'); render(); };
  const slot = (key, name) => { const s = state.artSizes[key]; return h('div', { class: 'slot' }, h('div', { class: 'bar' }, h('span', {}, name, h('span', { class: 'dim' }, s ? `  ${s[0]} x ${s[1]}` : '  transparent PNG')), pick('image/png', g.art[key] ? 'Replace' : 'Choose', upload(key))), h('div', { class: 'pic' }, g.art[key] ? h('img', { src: fileUrl(game, g.art[key]), alt: `${name} art` }) : 'No image')); };
  put(main, slot('hero', 'Hero'), h('div', { style: 'height:14px' }), h('div', { class: 'art' }, h('div', { style: 'display:grid;gap:14px' }, slot('landscape', 'Landscape'), slot('logo', 'Logo'), slot('icon', 'Icon')), slot('portrait', 'Portrait')),
    h('div', { class: 'row', style: 'margin:18px 0 8px' }, h('h3', { style: 'margin:0' }, 'Screenshots'), pick('image/png,image/jpeg,image/webp', 'Add', upload('screenshot'))),
    h('div', { class: 'shots' }, g.screenshots.map((p, i) => h('div', { class: 'slot' }, h('div', { class: 'pic' }, h('img', { src: fileUrl(game, p), alt: `Screenshot ${i + 1}` })), h('div', { class: 'bar', style: 'border:0' }, h('span', { class: 'dim' }, i + 1),
      h('button', { class: 'small', disabled: i === 0, onclick: run(async () => { const s = [...g.screenshots]; [s[i - 1], s[i]] = [s[i], s[i - 1]]; await saveData(game, { ...g, screenshots: s }); render(); }) }, 'Move left'),
      h('button', { class: 'small', onclick: run(async () => { await saveData(game, { ...g, screenshots: g.screenshots.filter((_, k) => k !== i) }, 'Removed. The file stays in the folder.'); render(); }) }, 'Remove'))))));
}
function achievementsTab(main, game) {
  const g = structuredClone(game.data), rows = h('div', {}), touch = () => { dirty = true; }, saved = new Set(game.data.achievements.map(a => a.id));
  const icon = (a, which) => { const path = which === 'locked' ? a.iconLocked : a.icon; return pick('image/png', path ? h('img', { src: fileUrl(game, path), alt: which }) : 'Add', async f => { if (dirty || !saved.has(a.id)) throw new Error('Save the list first, then add icons'); state = await call('POST', `/api/games/${g.id}/art?slot=achievement:${a.id}:${which}`, f); toast('Icon saved'); render(); }, 'icon'); };
  const draw = () => refill(rows, h('div', { class: 'ach title' }, h('span', {}, 'Icon'), h('span', {}, 'Locked'), h('span', {}, 'ID'), h('span', {}, 'Name'), h('span', {}, 'Description'), h('span', {}, 'Goal'), h('span', {}, 'Hidden'), h('span', {})), ...g.achievements.map((a, i) => {
    const input = (k, props = {}) => h('input', { value: a[k], 'aria-label': k, oninput: e => { a[k] = props.type === 'number' ? Number(e.target.value) : e.target.value; touch(); }, ...props });
    return h('div', { class: 'ach' }, icon(a, 'unlocked'), icon(a, 'locked'), input('id', { class: 'mono', pattern: '[a-z0-9_\\-]{1,48}', required: true }), input('name', { required: true }), input('description'), input('maxProgress', { type: 'number', min: 1, step: 1 }), h('input', { type: 'checkbox', checked: a.hidden, 'aria-label': 'Hidden', onchange: e => { a.hidden = e.target.checked; touch(); } }), h('button', { type: 'button', class: 'small', onclick: () => { g.achievements.splice(i, 1); touch(); draw(); } }, 'Delete'));
  }), g.achievements.length ? null : h('p', { class: 'dim' }, 'No achievements yet. Add one, then use its ID in the Jockstar blocks.'));
  draw();
  put(main, h('form', { onsubmit: run(async () => { await saveData(game, g); render(); }) }, rows, h('p', { class: 'dim' }, 'A goal above 1 makes the achievement count progress. Changes reach players with the next published build.'), h('div', { class: 'row' }, h('button', { class: 'primary' }, 'Save'), h('button', { type: 'button', onclick: () => { g.achievements.push({ id: '', name: '', description: '', icon: '', iconLocked: '', hidden: false, maxProgress: 1 }); touch(); draw(); } }, 'Add achievement'))));
}
async function projectTab(main, game) {
  const out = h('div', {});
  const show = ({ report: r, project }) => {
    if (!r) { refill(out, h('p', { class: 'dim' }, 'No project yet. Import an .sb3 file from Scratch or TurboWarp.')); return; }
    const fact = (l, v) => h('div', {}, h('span', {}, l), v);
    const unknown = r.achievementIds.filter(id => !game.data.achievements.some(a => a.id === id));
    refill(out, h('p', {}, h('span', { class: `tag ${r.ok && !unknown.length ? 'ok' : 'bad'}` }, r.ok && !unknown.length ? 'Ready to build' : 'Needs attention'), h('span', { class: 'mono dim' }, project)),
      h('div', { class: 'facts' }, fact('Stage', `${r.stage.width} x ${r.stage.height}`), fact('Frame rate', `${r.stage.framerate} fps`), fact('Interpolation', r.twconfig?.interpolation ? 'On' : 'Off'), fact('Sprites', r.sprites), fact('Blocks', r.blocks.toLocaleString()), fact('Costumes', r.costumes), fact('Sounds', r.sounds), fact('File size', megabytes(r.bytes))),
      r.errors.map(e => h('div', { class: 'note bad' }, e)), unknown.length ? h('div', { class: 'note bad' }, `Achievements used by blocks but not defined: ${unknown.join(', ')}`) : null, r.warnings.map(w => h('div', { class: 'note warn' }, w)),
      h('h3', {}, 'Extensions'), r.extensions.length ? h('table', {}, h('tr', {}, ['Extension', 'Status', 'Details', ''].map(t => h('th', {}, t))), r.extensions.map(x => { const allowed = game.data.allowedExtensions.includes(x.id); return h('tr', {}, h('td', { class: 'mono' }, x.id), h('td', {}, h('span', { class: `tag ${{ ok: 'ok', review: 'warn', unsupported: 'bad' }[x.status]}` }, { ok: 'Supported', review: 'Needs review', unsupported: 'Not supported' }[x.status])), h('td', { class: 'dim' }, x.note), h('td', { class: 'actions' }, x.status === 'review' || allowed ? h('button', { class: 'small', onclick: run(async () => { state = await call('POST', `/api/games/${game.data.id}/allow`, { id: x.id, allowed: !allowed }); render(); }) }, allowed ? 'Stop allowing' : 'Allow') : null)); })) : h('p', { class: 'dim' }, 'This project uses no extensions.'));
  };
  put(main, h('div', { class: 'row', style: 'margin-bottom:10px' }, pick('.sb3', game.data.project ? 'Import a new version' : 'Import .sb3', async f => { const r = await call('POST', `/api/games/${game.data.id}/project`, f); state = await call('GET', '/api/state'); game = state.games.find(g => g.data.id === game.data.id); show(r); toast('Project imported'); }), h('span', { class: 'dim' }, 'The import is copied into the game folder.')), out);
  show(await call('GET', `/api/games/${game.data.id}/inspect`));
}
async function buildsTab(main, game) {
  const id = game.data.id, { items } = await call('GET', `/api/games/${id}/builds`), log = h('div', { class: 'log mono', hidden: true });
  const start = () => { log.hidden = false; log.replaceChildren(); };
  const next = () => { const v = items.map(b => b.version.split('-')[0].split('.').map(Number)).sort((a, b) => b[0] - a[0] || b[1] - a[1] || b[2] - a[2])[0]; return v ? `${v[0]}.${v[1]}.${v[2] + 1}` : '1.0.0'; };
  const version = h('input', { value: next(), required: true, pattern: '\\d+\\.\\d+\\.\\d+(-[0-9A-Za-z.\\-]+)?', class: 'mono', style: 'width:110px' }), notes = h('input', { placeholder: 'What changed', style: 'flex:1;min-width:200px', 'aria-label': 'Release notes' });
  const ready = state.keys.state === 'ready' && !!game.data.project;
  put(main, h('form', { class: 'row', style: 'max-width:980px;flex-wrap:nowrap', onsubmit: run(async () => { start(); await stream(`/api/games/${id}/build`, { version: version.value, notes: notes.value }, log); toast('Build finished'); await reload(); }) }, version, notes, h('button', { class: 'primary', disabled: !ready }, 'Build')),
    ready ? null : h('p', { class: 'note warn' }, game.data.project ? 'Open Server and keys to get the signing keys ready.' : 'Import a project first.'), log);
  const reload = async () => { const keep = [...log.childNodes]; await render(); const l = document.querySelector('.log'); if (l) { l.hidden = false; l.append(...keep); } };
  const publish = b => {
    const channel = h('input', { value: 'stable', pattern: '[a-z0-9\\-]{1,20}', required: true, list: 'channels' }), when = h('input', { type: 'datetime-local', value: localInput(), disabled: true }), later = h('input', { type: 'checkbox', onchange: () => { when.disabled = !later.checked; } }), url = h('input', { type: 'url', placeholder: 'Leave empty to upload to the server' });
    dialog(`Publish ${b.version}`, h('div', { class: 'form' }, field('Channel', channel, 'wide'), h('datalist', { id: 'channels' }, h('option', { value: 'stable' }), h('option', { value: 'beta' })), h('label', { class: 'check wide' }, later, 'Schedule for later'), field('Goes live', when, 'wide'), b.uploaded ? null : field('Package address, for outside hosting', url, 'wide')), { label: 'Publish', submit: async () => { start(); await stream(`/api/games/${id}/publish`, { buildId: b.buildId, channel: channel.value, publishAt: later.checked ? new Date(when.value).toISOString() : '', packageUrl: url.value }, log); toast(later.checked ? 'Scheduled' : 'Published'); await reload(); } });
  };
  const older = b => items.some(x => x.channels.length && x.createdAt > b.createdAt);
  const rollback = b => {
    const channels = [...new Set(items.flatMap(x => x.channels))].filter(c => !b.channels.includes(c)), channel = select(channels.map(c => [c, c]), channels[0]);
    dialog(older(b) ? `Roll back to ${b.version}` : `Make ${b.version} live`, h('div', { class: 'form' }, field('Channel', channel, 'wide'), h('p', { class: 'dim wide' }, `Players get this version with their next update check.${older(b) ? ' Newer versions leave the release list.' : ''}`)), { label: older(b) ? 'Roll back' : 'Make live', submit: async () => { await call('POST', `/api/games/${id}/channel`, { channel: channel.value, buildId: b.buildId }); toast(`${channel.value} now serves ${b.version}`); await reload(); } });
  };
  put(main, h('h3', {}, 'Builds'), items.length ? h('table', {}, h('tr', {}, ['Version', 'Made', 'Size', 'Where', 'Notes', ''].map(t => h('th', {}, t))), items.map(b => h('tr', {}, h('td', { class: 'mono', title: b.buildId }, b.version), h('td', {}, date(b.createdAt)), h('td', {}, megabytes(b.size)),
    h('td', {}, b.channels.map(c => h('span', { class: 'tag live' }, c)), b.scheduled.map(s => h('span', { class: 'tag warn' }, `${s.channel}, ${date(s.publishAt)}`)), b.uploaded ? (b.channels.length + b.scheduled.length ? null : h('span', { class: 'tag' }, 'On the server')) : h('span', { class: 'tag' }, 'This computer')), h('td', { class: 'dim' }, b.notes),
    h('td', { class: 'actions' }, b.local ? h('button', { class: 'small', onclick: run(async () => { const tab = open('about:blank'); try { const { url } = await call('POST', `/api/games/${id}/play`, { buildId: b.buildId }); if (tab) { tab.opener = null; tab.location = url; } else toast(`Open ${url}`); } catch (e) { tab?.close(); throw e; } }) }, 'Test play') : null,
      b.uploaded && !b.channels.length && items.some(x => x.channels.length) ? h('button', { class: 'small', onclick: () => rollback(b) }, older(b) ? 'Roll back' : 'Make live') : null,
      b.local ? h('button', { class: 'small', disabled: !state.user, title: state.user ? '' : 'Sign in first', onclick: () => publish(b) }, 'Publish') : null)))) : h('p', { class: 'dim' }, 'No builds yet.'));
}
function codesTab(main, game) {
  if (needServer(main)) return;
  const count = h('input', { type: 'number', value: 5, min: 1, max: 500, style: 'width:90px' }), out = h('textarea', { readOnly: true, rows: 12, class: 'mono', hidden: true, style: 'max-width:420px' }), tools = h('div', { class: 'row', hidden: true }, h('button', { onclick: run(async () => { await navigator.clipboard.writeText(out.value); toast('Copied'); }) }, 'Copy'), h('button', { onclick: () => { const a = h('a', { href: URL.createObjectURL(new Blob([out.value])), download: `${game.data.id}-codes.txt` }); a.click(); URL.revokeObjectURL(a.href); } }, 'Save as text'));
  put(main, h('p', {}, 'Each code adds this game to one account.'), h('form', { class: 'row', onsubmit: run(async () => { const { codes } = await call('POST', `/api/games/${game.data.id}/codes`, { count: Number(count.value) }); out.value = codes.join('\n'); out.hidden = tools.hidden = false; toast(`${codes.length} codes made`); }) }, count, h('button', { class: 'primary' }, 'Make codes')), h('p', { class: 'dim' }, 'The server keeps only hashes. Save the codes now, they are not shown again.'), out, tools);
}
async function newsPage(main) {
  put(main, h('div', { class: 'head' }, h('h1', {}, 'News')));
  if (needServer(main)) return;
  let { items } = await call('GET', '/api/news');
  const name = id => (id ? state.games.find(g => g.data.id === id)?.data.title ?? id : 'Jockstar'), list = h('div', {});
  const edit = n => {
    const v = { kind: 'news', gameId: '', title: '', summary: '', body: '', art: '', ...n }, bind = (k, tag = 'input', props = {}) => h(tag, { value: v[k] ?? '', oninput: e => { v[k] = e.target.value; }, ...props });
    const when = h('input', { type: 'datetime-local', value: localInput(n?.publishedAt) }), pic = h('div', { class: 'row' });
    const art = () => refill(pic, ...[v.art ? h('img', { src: v.art.startsWith('/v1/') ? `/api/asset?path=${encodeURIComponent(v.art)}` : '', alt: 'Picture', style: 'height:64px;border-radius:2px' }) : null, pick('image/png,image/jpeg,image/webp', v.art ? 'Replace picture' : 'Add picture', async f => { v.art = (await call('POST', '/api/news/art', f)).url; art(); }), v.art ? h('button', { type: 'button', onclick: () => { v.art = ''; art(); } }, 'Remove picture') : null]);
    art();
    dialog(n?.id ? 'Edit post' : 'New post', h('div', { class: 'form' }, field('Title', bind('title', 'input', { required: true, maxLength: 200 }), 'wide'), field('About', select([['', 'Jockstar'], ...state.games.map(g => [g.data.id, g.data.title])], v.gameId ?? '', { onchange: e => { v.gameId = e.target.value; } })), field('Kind', select([['news', 'News'], ['patch', 'Patch notes']], v.kind, { onchange: e => { v.kind = e.target.value; } })), field('Goes live', when), field('Summary', bind('summary', 'input', { maxLength: 500 }), 'wide'), field('Text', bind('body', 'textarea', { rows: 9 }), 'wide'), h('div', { class: 'wide' }, pic)),
      { label: n?.id && !n.archived ? 'Save' : 'Post', submit: async () => { ({ items } = await call('POST', '/api/news', { ...v, publishedAt: new Date(when.value).toISOString() })); draw(); toast('Post saved'); } }, true);
  };
  const draw = () => refill(list, items.length ? h('table', {}, h('tr', {}, ['Title', 'About', 'Kind', 'Date', 'Status', ''].map(t => h('th', {}, t))), items.map(n => { const later = Date.parse(n.publishedAt) > Date.now(); return h('tr', {}, h('td', {}, n.title), h('td', {}, name(n.gameId)), h('td', {}, n.kind === 'patch' ? 'Patch notes' : 'News'), h('td', {}, date(n.publishedAt)), h('td', {}, n.archived ? h('span', { class: 'tag' }, 'Archived') : later ? h('span', { class: 'tag warn' }, 'Scheduled') : h('span', { class: 'tag live' }, 'Live')),
    h('td', { class: 'actions' }, h('button', { class: 'small', onclick: () => edit(n) }, n.archived ? 'Edit and post again' : 'Edit'), n.archived ? null : h('button', { class: 'small', onclick: run(async () => { ({ items } = await call('POST', '/api/news/archive', { id: n.id })); draw(); toast('Archived. Players no longer see it.'); }) }, 'Archive'))); })) : h('p', { class: 'dim' }, 'No posts yet.'));
  put(main, h('div', { class: 'row', style: 'margin-bottom:8px' }, h('button', { class: 'primary', onclick: () => edit() }, 'New post')), list);
  draw();
}
function launcherPage(main) {
  put(main, h('div', { class: 'head' }, h('h1', {}, 'Launcher update')));
  if (needServer(main)) return;
  let file = null;
  const version = h('input', { required: true, pattern: '\\d+\\.\\d+\\.\\d+', placeholder: '1.0.1', class: 'mono' }), channel = h('input', { value: 'stable', pattern: '[a-z0-9\\-]{1,20}', required: true }), url = h('input', { type: 'url', required: true, placeholder: 'https://' }), notes = h('textarea', { rows: 4 }), chosen = h('span', { class: 'dim' }, 'No file chosen'), out = h('div', {});
  put(main, h('p', {}, 'Signs JockstarSetup.exe and tells installed launchers about it. Upload the same file to its download address first.'),
    h('form', { onsubmit: run(async () => { if (!file) throw new Error('Choose the installer'); const q = new URLSearchParams({ version: version.value, channel: channel.value, url: url.value, notes: notes.value }); const p = await call('POST', `/api/launcher-update?${q}`, file); refill(out, h('h3', {}, 'Published'), h('div', { class: 'facts' }, [['Version', p.version], ['Channel', p.channel], ['Size', megabytes(p.size)], ['SHA-256', p.sha256.slice(0, 16)]].map(([l, v]) => h('div', {}, h('span', {}, l), v)))); toast('The update is signed and live'); }) },
      h('div', { class: 'form' }, h('div', { class: 'row wide' }, pick('.exe', 'Choose installer', async f => { file = f; chosen.textContent = `${f.name}, ${megabytes(f.size)}`; }), chosen), field('Version', version), field('Channel', channel), h('span', {}), field('Download address', url, 'wide'), field('Notes', notes, 'wide')), h('div', { class: 'row', style: 'margin-top:10px' }, h('button', { class: 'primary', disabled: state.keys.state !== 'ready' }, 'Sign and publish'))), out);
}
function keysPage(main) {
  const k = state.keys;
  const server = h('input', { type: 'url', value: state.server, required: true }), user = h('input', { required: true, autocomplete: 'username' }), password = h('input', { type: 'password', required: true, autocomplete: 'current-password' }), phrase = h('input', { type: 'password', autocomplete: 'new-password' });
  put(main, h('h1', {}, 'Server and keys'), h('h3', {}, 'Server'),
    state.user ? h('p', {}, `Signed in as ${state.user.displayName} (${state.user.username}) on `, h('span', { class: 'mono' }, state.server)) : h('form', { style: 'max-width:420px', onsubmit: run(async () => { state = await call('POST', '/api/login', { server: server.value, username: user.value, password: password.value }); toast('Signed in'); render(); }) }, h('div', { class: 'form' }, field('Address', server, 'wide'), field('Username', user, 'wide'), field('Password', password, 'wide')), h('div', { class: 'row', style: 'margin-top:10px' }, h('button', { class: 'primary' }, 'Sign in'))),
    h('h3', {}, 'Signing keys'), h('p', { class: 'mono dim' }, k.dir));
  if (k.state === 'missing') put(main, h('p', {}, 'Releases need a signing key. Make one set and back the folder up: launchers only accept updates signed with it.'), h('form', { class: 'row', style: 'max-width:520px;flex-wrap:nowrap', onsubmit: run(async () => { state = await call('POST', '/api/keys', { passphrase: phrase.value }); toast('Keys made'); render(); }) }, h('div', { style: 'flex:1' }, field('Passphrase, optional', phrase)), h('button', { class: 'primary', style: 'align-self:end' }, 'Make keys')));
  if (k.state === 'locked') put(main, h('form', { class: 'row', style: 'max-width:520px;flex-wrap:nowrap', onsubmit: run(async () => { state = await call('POST', '/api/unlock', { passphrase: phrase.value }); toast('Keys unlocked'); render(); }) }, h('div', { style: 'flex:1' }, field('Passphrase', phrase)), h('button', { class: 'primary', style: 'align-self:end' }, 'Unlock')));
  if (k.state === 'broken') put(main, h('div', { class: 'note bad' }, k.message));
  if (k.trust) put(main, h('table', { style: 'max-width:820px' }, h('tr', {}, ['Key', 'Signs'].map(t => h('th', {}, t))), k.trust.keys.map(x => h('tr', {}, h('td', { class: 'mono' }, x.keyId), h('td', {}, x.usage.map(u => ({ release: 'Game releases', license: 'Licenses', 'launcher-update': 'Launcher updates' })[u]).join(', '))))), h('div', { class: 'row', style: 'margin-top:10px' }, h('button', { onclick: run(async () => { await navigator.clipboard.writeText(JSON.stringify(k.trust)); toast('Copied. Put it in trust.json and TRUSTED_KEYS.'); }) }, 'Copy trust.json')));
}

state = await call('GET', '/api/state');
render();
