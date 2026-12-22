// Grand Seas harness core. Runs the same way in Node (headless TurboWarp VM) and in a browser page (TurboWarp player).
// No real-time waiting: the VM is stepped frame by frame on a virtual clock, so 10 game seconds take as long as the
// CPU needs to compute 300 frames. Everything returned is plain JSON so the browser backend can pass it out.
(function (root) {
'use strict';
function GSCore(vm) {
    const rt = vm.runtime;
    const FPS = rt.frameLoop ? rt.frameLoop.framerate || 30 : 30;
    const FRAME_MS = 1000 / FPS;

    // ---- virtual clock: Date.now() only moves when we step. Inside a step it follows real time (capped), so the
    // sequencer's work-time budget and warp timers still behave like on a fast machine.
    const realNow = Date.now.bind(Date);
    const clock = { t: realNow(), inStep: false, stepStart: 0 };
    Date.now = () => clock.inStep ? clock.t + Math.min(realNow() - clock.stepStart, FRAME_MS * 0.9) : clock.t;
    if (rt.frameLoop && rt.frameLoop.running) rt.frameLoop.stop();
    rt.currentStepTime = FRAME_MS;

    // headless fidelity: without a renderer the VM never requests a redraw, so the sequencer would run every loop
    // several times per frame (until its work-time budget runs out). Request it exactly where the renderer path does
    // (visual change on a visible sprite), which gives TurboWarp's real one-tick-per-frame behaviour.
    if (!rt.renderer) {
        const RT = rt.getTargetForStage().constructor.prototype;
        if (!RT.__gsRedraw) {
            RT.__gsRedraw = true;
            ['setXY', 'setDirection', 'setVisible', 'setSize', 'setEffect', 'clearEffects', 'setCostume', 'setRotationStyle',
             'goToFront', 'goToBack', 'goForwardLayers', 'goBackwardLayers', 'goBehindOther'].forEach(m => {
                const orig = RT[m];
                RT[m] = function (...a) { const r = orig.apply(this, a); if (!this.isStage && this.visible && !this.runtime.renderer) this.runtime.requestRedraw(); return r; };
            });
        }
    }
    let frame = 0;
    const errors = [];
    rt.on('RUNTIME_ERROR', e => errors.push(String(e)));
    const answers = [];
    rt.on('QUESTION', q => { if (q !== null && answers.length) { const a = answers.shift(); rt.emit('ANSWER', a); rt.emit('QUESTION', null); } });   // null hides the player's prompt box

    const stage = () => rt.getTargetForStage();
    const findVar = (target, name) => Object.values(target.variables).find(v => v.name === name);
    const sv = name => { const v = findVar(stage(), name); if (!v) throw new Error('no stage variable/list "' + name + '"'); return v; };
    const num = x => (typeof x === 'string' && x.trim() !== '' && !isNaN(Number(x))) ? Number(x) : x;
    const spriteTargets = name => rt.targets.filter(t => t.sprite && t.sprite.name === name);
    const costumeName = t => t.getCostumes()[t.currentCostume].name;
    const tv = (t, n) => { const v = findVar(t, n); return v ? v.value : undefined; };

    // fresh-load snapshot: every variable/list and sprite property as stored in the .sb3, taken before the first frame.
    // reset() puts them back and presses the green flag, which is the same as opening the file again (but instant).
    const copy = v => Array.isArray(v) ? v.slice() : v;
    const snap = rt.targets.filter(t => t.isOriginal).map(t => ({
        t, vars: Object.values(t.variables).map(v => [v, copy(v.value)]),
        props: { x: t.x, y: t.y, direction: t.direction, size: t.size, visible: t.visible, costume: t.currentCostume, effects: Object.assign({}, t.effects) },
    }));
    function reset() {
        rt.stopAll();                                    // disposes clones, clears questions
        for (const s of snap) {
            for (const [v, val] of s.vars) v.value = copy(val);
            const t = s.t, p = s.props;
            if (!t.isStage) { t.setXY(p.x, p.y, true); t.setDirection(p.direction); t.setSize(p.size); t.setVisible(p.visible); t.clearEffects();
                Object.entries(p.effects).forEach(([k, v]) => t.setEffect(k, v)); }
            t.setCostume(p.costume);
        }
        rt.greenFlag();                                  // also resets the project timer, as a fresh load would
        errors.length = 0;
    }
    const api = {
        FPS,
        size: () => [rt.stageWidth, rt.stageHeight],
        frame: () => frame,
        time: () => frame / FPS,
        // ---- stepping
        // async: promise-based blocks (ask and wait, etc.) settle in the microtask queue between frames
        async step(n = 1) {
            for (let i = 0; i < n; i++) {
                clock.inStep = true; clock.stepStart = realNow();
                try { rt._step(); } finally { clock.inStep = false; }
                clock.t += FRAME_MS; frame++;
                for (let k = 0; k < 4; k++) await null;
            }
            return frame;
        },
        seconds(s) { return api.step(Math.max(1, Math.round(s * FPS))); },
        // step until pred() is truthy; pred is a function or a JS expression string evaluated against this api (g)
        async until(pred, maxSeconds = 20) {
            const f = typeof pred === 'function' ? pred : new Function('g', 'with (g) { return (' + pred + '); }');
            const max = Math.round(maxSeconds * FPS);
            for (let i = 0; i < max; i++) { if (f(api)) return true; await api.step(1); }
            return !!f(api);
        },
        // ---- stage variables and lists (lists come back as arrays; numeric strings become numbers)
        get(name) { const v = sv(name).value; return Array.isArray(v) ? v.map(num) : num(v); },
        set(name, value) { const v = sv(name); v.value = Array.isArray(value) ? value.slice() : value; return value; },
        item(list, i) { return num(sv(list).value[i - 1]); },
        setItem(list, i, value) { sv(list).value[i - 1] = value; sv(list)._monitorUpToDate = false; return value; },
        vars(names) { const o = {}; names.forEach(n => { o[n] = api.get(n); }); return o; },
        allVars() { const o = {}; Object.values(stage().variables).forEach(v => { if (v.type !== 'broadcast_msg') o[v.name] = v.value; }); return o; },
        // ---- sprites / clones
        sprites(name, filter) {
            return spriteTargets(name).filter(t => !filter || Object.keys(filter).every(k => String(tv(t, k)) === String(filter[k])))
                .map(t => {
                    const local = {}; Object.values(t.variables).forEach(v => { local[v.name] = v.value; });
                    return { clone: !t.isOriginal, visible: t.visible, x: t.x, y: t.y, size: t.size, costume: costumeName(t), vars: local };
                });
        },
        spriteSet(name, filter, varName, value) {
            let n = 0; spriteTargets(name).forEach(t => {
                if (filter && !Object.keys(filter).every(k => String(tv(t, k)) === String(filter[k]))) return;
                const v = findVar(t, varName); if (v) { v.value = value; n++; }
            }); return n;
        },
        cloneCount(name) { return name ? spriteTargets(name).filter(t => !t.isOriginal).length : rt._cloneCounter; },
        clickSprite(name, filter) {
            const t = spriteTargets(name).find(t => !filter || Object.keys(filter).every(k => String(tv(t, k)) === String(filter[k])));
            if (!t) return false; rt.startHats('event_whenthisspriteclicked', null, t); return true;
        },
        // ---- input
        keyDown(key) { vm.postIOData('keyboard', { key, isDown: true }); },
        keyUp(key) { vm.postIOData('keyboard', { key, isDown: false }); },
        async press(key, holdFrames = 3, afterFrames = 3) { api.keyDown(key); await api.step(holdFrames); api.keyUp(key); await api.step(afterFrames); },
        async hold(key, seconds) { api.keyDown(key); await api.seconds(seconds); api.keyUp(key); },
        mouse(x, y, down) { // stage coords (origin at the centre)
            const W = rt.stageWidth, H = rt.stageHeight;
            vm.postIOData('mouse', { x: x + W / 2, y: H / 2 - y, canvasWidth: W, canvasHeight: H, isDown: down === undefined ? undefined : !!down });
        },
        answer(text) { answers.push(String(text)); },
        broadcast(name) { rt.startHats('event_whenbroadcastreceived', { BROADCAST_OPTION: name }); },
        // ---- game helpers
        status() {
            const s = {};
            ['GameState', 'Busy', 'UIMode', 'PX', 'PY', 'InDoor', 'Level', 'XP', 'Gold', 'HP', 'MaxHP', 'Energy', 'ActiveSlot',
             'QStep', 'QActive', 'QProg', 'ShuQ', 'ChiefDown', 'ZoneNow', 'NearNPC', 'DialogId'].forEach(n => {
                const v = findVar(stage(), n); if (v) s[n] = num(v.value);
            });
            s.Owned = api.get('Owned'); s.Equip = api.get('Equip');
            s.frame = frame; s.clones = rt._cloneCounter; s.errors = errors.length;
            return s;
        },
        reset,
        errors: () => errors.slice(),
        ready: () => api.get('GameState') === 'game' && Number(api.get('Busy')) === 0,
    };
    return api;
}
if (typeof module !== 'undefined' && module.exports) module.exports = GSCore; else root.GSCore = GSCore;
})(typeof window !== 'undefined' ? window : globalThis);
