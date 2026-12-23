#!/usr/bin/env node
// Packages the build as one standalone page. Browsers keep a page silent until it is clicked, so it opens with one plain "Click to start".
//   node package.js [in.sb3] [out.html]     (default: ../builds/Aethermon.sb3 -> .html next to it)
const fs = require('fs'), path = require('path');
const { need, BUILD, STORAGE } = require('./session');
const Packager = need('@turbowarp/packager'), JSZip = need('@turbowarp/jszip');

// Runs in the page. The start screen says what to do; Enter and Space work as well as a click. A window that loses the focus never hears its keys
// go up, so they are let go for it. The player ignores Tab and the browser would move the focus with it, so it is caught and passed on to the game.
function page() {
    const start = document.getElementById('launch'); start.textContent = 'Click to start'; start.tabIndex = 0; start.setAttribute('role', 'button');
    const begin = e => { if (!start.hidden && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); start.click(); } }; window.addEventListener('keydown', begin);
    const tab = isDown => e => { if (e.key !== 'Tab' || e.ctrlKey || e.altKey || e.metaKey || !start.hidden) return; e.preventDefault(); e.stopPropagation(); window.vm.postIOData('keyboard', { key: '\t', isDown }); };
    window.addEventListener('keydown', tab(true), true); window.addEventListener('keyup', tab(false), true);
    window.addEventListener('blur', () => { for (const key of ['\t', 'Enter', 'Escape', 'Backspace', 'Shift', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ..." abcdefghijklmnopqrstuvwxyz0123456789-_.'"]) window.vm.postIOData('keyboard', { key, isDown: false }); });
}
// TurboWarp keeps every picture it has drawn until the page is closed. The valley alone is 187 large ones, so beyond ROOM megabytes the large pictures
// seen longest ago are let go. They are made again from the file when the player comes back; the game warms what is about to come into view.
function free() {
    const LARGE = 300, ROOM = 110, skins = new Map(), vm = window.vm, S = window.FREED = { times: 0, held: 0 };
    const cost = s => s._scaledMIPs.reduce((a, t, i) => t ? a + s.size[0] * s.size[1] * 4 * 4 ** (i - 8) / 1e6 : a, 0);
    const watch = s => { const get = s.getTexture; s.getTexture = function (scale) { skins.delete(s); skins.set(s, performance.now()); return get.call(this, scale); }; };      // the one seen last is last
    for (const t of vm.runtime.targets) for (const c of t.getCostumes()) { const s = vm.renderer._allSkins[c.skinId]; if (s && s.resetMIPs && Math.max(...s.size) > LARGE) watch(s); }
    setInterval(() => { const now = performance.now(); S.held = 0; for (const s of skins.keys()) S.held += cost(s); for (const [s, seen] of skins) { if (S.held <= ROOM || now - seen < 5000) break; S.held -= cost(s); s.resetMIPs(); s._canvas.width = s._canvas.height = 1; skins.delete(s); S.times++; } }, 1000);
}
const CSS = '#launch { background: #000; color: #fff; font: 700 22px "Nunito Sans", Avenir, "Segoe UI", system-ui, sans-serif; letter-spacing: .02em; outline: none; } .control-button { opacity: .35; } .control-button:hover { opacity: 1; }';

(async () => {
    const inFile = path.resolve(process.argv[2] || BUILD), outFile = path.resolve(process.argv[3] || inFile.replace(/\.sb3$/, '.html'));
    const zip = await JSZip.loadAsync(fs.readFileSync(inFile)), project = JSON.parse(await zip.file('project.json').async('string'));
    const text = Object.values(project.targets.find(t => t.isStage).comments).find(c => /_twconfig_/.test(c.text)).text, cfg = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1));
    Object.values(project.targets.find(t => t.isStage).variables).find(v => v[0] === 'HasTab')[1] = 1;      // the hint in the corner says Tab here, because Escape would leave the full screen
    project.extensionURLs.localstorage = 'data:text/javascript;base64,' + fs.readFileSync(STORAGE).toString('base64');      // carried in the page, so it works offline
    const buf = await zip.file('project.json', JSON.stringify(project)).generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
    const p = new Packager.Packager(); p.project = await Packager.loadProject(buf);
    const o = p.options;
    o.stageWidth = cfg.width; o.stageHeight = cfg.height; o.framerate = cfg.framerate; o.interpolation = cfg.interpolation; o.highQualityPen = cfg.hq; o.maxClones = cfg.runtimeOptions.maxClones; o.fencing = cfg.runtimeOptions.fencing; o.miscLimits = cfg.runtimeOptions.miscLimits;
    o.resizeMode = 'preserve-ratio'; o.autoplay = false; o.controls.fullscreen.enabled = true;
    o.appearance.background = '#000000'; o.appearance.foreground = '#ffffff'; o.appearance.accent = '#66ffcc'; o.loadingScreen.text = 'Loading';
    o.app.windowTitle = 'Aethermon'; o.app.packageName = 'aethermon'; o.custom.css = CSS; o.custom.js = `(${page})();document.getElementById('launch').addEventListener('click', ${free}, { once: true });`;
    const result = await p.package(); fs.writeFileSync(outFile, result.data);
    console.log('packaged', path.relative(process.cwd(), outFile), (result.data.length / 1e6).toFixed(1) + ' MB', o.stageWidth + 'x' + o.stageHeight, o.framerate + ' fps');
})().catch(e => { console.error(e); process.exit(1); });
