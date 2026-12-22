// Name: Jockstar
// ID: jockstar
// Description: Achievements, saves, profile and presence for games on the Jockstar Launcher.
// License: MIT

(function (Scratch) {
  'use strict';

  const LIMITS = { key: 64, value: 200 * 1024, presence: 80 };
  const ID_PATTERN = /^[a-z0-9_-]{1,48}$/;
  const SEND_GAP_MS = 25; // at most 40 messages a second; the player allows 60
  const REPLY_TIMEOUT_MS = 8000;

  const webview = typeof window === 'object' && window.chrome && window.chrome.webview ? window.chrome.webview : null;

  const state = {
    connected: false,
    ready: !webview,
    player: { id: 'local', displayName: 'Player' },
    language: (typeof navigator === 'object' && navigator.language) || 'en',
    achievements: new Map(),
    goals: new Map(),
    saves: new Map(),
    presence: null,
  };

  // Bridge: numbered requests, one reply each. Messages to the same slot replace each other while they wait in the queue.
  const waiting = new Map();
  const queue = new Map();
  let nextId = 1;
  let lastSend = 0;
  let timer = null;

  function send(op, args) {
    return new Promise((resolve, reject) => {
      const id = nextId++;
      const timeout = setTimeout(() => {
        waiting.delete(id);
        reject(new Error('No reply from the player'));
      }, REPLY_TIMEOUT_MS);
      waiting.set(id, { resolve, reject, timeout });
      webview.postMessage({ v: 1, id, op, args });
    });
  }

  function flush(all) {
    timer = null;
    for (const [slot, job] of queue) {
      queue.delete(slot);
      lastSend = Date.now();
      send(job.op, job.args).then(job.done, error => console.warn(`Jockstar: ${job.op} failed:`, error.message));
      if (!all) break;
    }
    if (queue.size) timer = setTimeout(flush, SEND_GAP_MS);
  }

  function post(slot, op, args, done) {
    if (!webview) return;
    queue.set(slot, { op, args, done });
    if (timer === null) {
      const wait = Math.max(0, lastSend + SEND_GAP_MS - Date.now());
      if (wait) timer = setTimeout(flush, wait);
      else flush();
    }
  }

  const text = value => Scratch.Cast.toString(value);
  const achievement = id => state.achievements.get(id) || { progress: 0, unlocked: false };

  function achievementId(value) {
    const id = text(value).trim();
    if (ID_PATTERN.test(id)) return id;
    console.warn(`Jockstar: "${id}" is not an achievement ID`);
    return null;
  }

  function saveKey(value) {
    const key = text(value);
    if (key.length >= 1 && key.length <= LIMITS.key) return key;
    console.warn('Jockstar: save keys have 1 to 64 characters');
    return null;
  }

  async function connect() {
    webview.addEventListener('message', event => {
      let reply = event.data;
      if (typeof reply === 'string') {
        try { reply = JSON.parse(reply); } catch { return; }
      }
      const job = reply && reply.v === 1 && waiting.get(reply.id);
      if (!job) return;
      waiting.delete(reply.id);
      clearTimeout(job.timeout);
      if (reply.ok) job.resolve(reply.result);
      else job.reject(new Error((reply.error && reply.error.message) || reply.error || 'Unknown error'));
    });
    window.addEventListener('pagehide', () => flush(true));
    const goals = fetch('jockstar/config.json').then(r => r.json()).then(c => c.achievements || [], () => []);
    try {
      const init = (await send('init', {})) || {};
      if (init.player) state.player = init.player;
      if (init.language) state.language = init.language;
      for (const a of init.achievements || []) state.achievements.set(a.id, { progress: Number(a.progress) || 0, unlocked: !!a.unlocked });
      for (const [key, value] of Object.entries(init.saves || {})) state.saves.set(key, text(value));
      for (const a of await goals) state.goals.set(a.id, a.maxProgress || 1);
      state.connected = true;
    } catch (error) {
      console.warn('Jockstar: running offline:', error.message);
    }
    state.ready = true;
  }
  const started = webview ? connect() : null;

  /** Runs now when the bridge is ready, else after it is. Keeps blocks instant once the game runs. */
  const whenReady = fn => (state.ready ? fn() : started.then(fn));

  class Jockstar {
    getInfo() {
      const { BlockType, ArgumentType } = Scratch;
      const id = { type: ArgumentType.STRING, defaultValue: 'first_win' };
      const key = { type: ArgumentType.STRING, defaultValue: 'best score' };
      return {
        id: 'jockstar',
        name: 'Jockstar',
        color1: '#c4841a',
        color2: '#a86f12',
        color3: '#8a5a0c',
        blocks: [
          { opcode: 'connected', blockType: BlockType.BOOLEAN, text: 'connected to Jockstar?' },
          '---',
          { opcode: 'unlock', blockType: BlockType.COMMAND, text: 'unlock achievement [ID]', arguments: { ID: id } },
          { opcode: 'progress', blockType: BlockType.COMMAND, text: 'set achievement [ID] progress to [VALUE]', arguments: { ID: id, VALUE: { type: ArgumentType.NUMBER, defaultValue: 1 } } },
          { opcode: 'unlocked', blockType: BlockType.BOOLEAN, text: 'achievement [ID] unlocked?', arguments: { ID: id } },
          '---',
          { opcode: 'save', blockType: BlockType.COMMAND, text: 'save game data [KEY] as [VALUE]', arguments: { KEY: key, VALUE: { type: ArgumentType.STRING, defaultValue: '100' } } },
          { opcode: 'read', blockType: BlockType.REPORTER, text: 'read game data [KEY]', arguments: { KEY: key } },
          { opcode: 'clear', blockType: BlockType.COMMAND, text: 'clear game data [KEY]', arguments: { KEY: key } },
          '---',
          { opcode: 'playerName', blockType: BlockType.REPORTER, text: 'player display name', disableMonitor: true },
          { opcode: 'playerId', blockType: BlockType.REPORTER, text: 'player ID', disableMonitor: true },
          { opcode: 'language', blockType: BlockType.REPORTER, text: 'current language', disableMonitor: true },
          { opcode: 'presence', blockType: BlockType.COMMAND, text: 'set rich presence to [TEXT]', arguments: { TEXT: { type: ArgumentType.STRING, defaultValue: 'In the main menu' } } },
        ],
      };
    }

    connected() { return whenReady(() => state.connected); }

    unlock(args) {
      const id = achievementId(args.ID);
      if (!id) return;
      return whenReady(() => {
        const a = achievement(id);
        if (a.unlocked) return;
        state.achievements.set(id, { progress: Math.max(a.progress, state.goals.get(id) || 1), unlocked: true });
        post(`unlock:${id}`, 'unlock', { id });
      });
    }

    progress(args) {
      const id = achievementId(args.ID);
      const value = Math.floor(Scratch.Cast.toNumber(args.VALUE));
      if (!id) return;
      return whenReady(() => {
        const a = achievement(id);
        if (a.unlocked || value <= a.progress) return;
        const goal = state.goals.get(id);
        state.achievements.set(id, { progress: value, unlocked: goal !== undefined && value >= goal });
        post(`progress:${id}`, 'progress', { id, value }, result => {
          if (result && result.unlocked) achievement(id).unlocked = true;
        });
      });
    }

    unlocked(args) {
      const id = achievementId(args.ID);
      return id ? whenReady(() => achievement(id).unlocked) : false;
    }

    save(args) {
      const key = saveKey(args.KEY);
      const value = text(args.VALUE);
      if (!key) return;
      if (new TextEncoder().encode(value).length > LIMITS.value) {
        console.warn(`Jockstar: "${key}" is over the 200 KB limit and was not saved`);
        return;
      }
      return whenReady(() => {
        if (state.saves.get(key) === value) return;
        state.saves.set(key, value);
        post(`save:${key}`, 'save', { key, value });
      });
    }

    read(args) {
      const key = saveKey(args.KEY);
      return key ? whenReady(() => (state.saves.has(key) ? state.saves.get(key) : '')) : '';
    }

    clear(args) {
      const key = saveKey(args.KEY);
      if (!key) return;
      return whenReady(() => {
        if (state.saves.delete(key)) post(`save:${key}`, 'clearSave', { key });
      });
    }

    playerName() { return whenReady(() => state.player.displayName); }
    playerId() { return whenReady(() => state.player.id); }
    language() { return whenReady(() => state.language); }

    presence(args) {
      const value = text(args.TEXT).slice(0, LIMITS.presence);
      return whenReady(() => {
        if (state.presence === value) return;
        state.presence = value;
        post('presence', 'presence', { text: value });
      });
    }
  }

  Scratch.extensions.register(new Jockstar());
})(Scratch);
