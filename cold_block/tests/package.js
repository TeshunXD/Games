#!/usr/bin/env node
// Packages the build as one standalone page: starts by itself, fills the window at 16:9, has a fullscreen button.
//   node package.js [in.sb3] [out.html]     (default: ../builds/Cold_Block.sb3 -> .html next to it)
const fs = require('fs');
const path = require('path');
const { need, build, ROOT } = require('./session');
const Packager = need('@turbowarp/packager');
const JSZip = need('@turbowarp/jszip');

// Runs in the packaged page. The player ignores Tab and the browser would move the focus with it, so it is caught here and passed on as the
// tab character. A window that loses the focus never hears its keys go up, so they are let go for it.
function keys() {
    const send = (key, isDown) => window.vm.postIOData('keyboard', { key, isDown });
    for (const type of ['keydown', 'keyup']) window.addEventListener(type, e => {
        if (e.key !== 'Tab' || e.ctrlKey || e.altKey || e.metaKey) return;
        e.preventDefault(); e.stopImmediatePropagation(); send('\t', type === 'keydown');
    }, true);
    window.addEventListener('blur', () => { for (const key of ['\t', 'w', 'a', 's', 'd', 'e', 'p', ' ', 'Shift', 'Enter', 'Escape', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) send(key, false); });
}

(async () => {
    const inFile = path.resolve(process.argv[2] || build());
    const outFile = path.resolve(process.argv[3] || inFile.replace(/\.sb3$/, '.html'));
    const zip = await JSZip.loadAsync(fs.readFileSync(inFile)), project = JSON.parse(await zip.file('project.json').async('string')), stage = project.targets.find(t => t.isStage);
    // Tab pauses here: the script below hands it to the game, and HasTab makes the prompts say so (gen/controls.py)
    Object.values(stage.variables).find(v => v[0] === 'HasTab')[1] = 1;
    const buf = await zip.file('project.json', JSON.stringify(project)).generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
    // the window title follows the game's name in gen/world.py
    const title = /^TITLE = "([^"]+)"/m.exec(fs.readFileSync(path.join(ROOT, 'gen', 'world.py'), 'utf8'))[1].toLowerCase().replace(/\b\w/g, c => c.toUpperCase());
    const text = Object.values(stage.comments).find(c => /_twconfig_/.test(c.text)).text;
    const cfg = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1));

    const p = new Packager.Packager();
    p.project = await Packager.loadProject(buf);
    const o = p.options;
    o.stageWidth = cfg.width; o.stageHeight = cfg.height; o.framerate = cfg.framerate; o.interpolation = cfg.interpolation; o.highQualityPen = cfg.hq;
    o.maxClones = cfg.runtimeOptions.maxClones; o.fencing = cfg.runtimeOptions.fencing;
    o.resizeMode = 'preserve-ratio';
    o.autoplay = true;
    o.controls.fullscreen.enabled = true;
    o.appearance.background = '#121118'; o.appearance.accent = '#fcefc6';
    o.loadingScreen.text = 'Loading...';
    o.app.windowTitle = title; o.app.packageName = title.toLowerCase().replace(/\W+/g, '-');
    o.custom.js = `(${keys})();`;
    const result = await p.package();
    fs.writeFileSync(outFile, result.data);
    console.log('packaged', path.relative(process.cwd(), outFile), (result.data.length / 1e6).toFixed(1) + ' MB', '"' + title + '"', o.stageWidth + 'x' + o.stageHeight, o.framerate + ' fps');
})().catch(e => { console.error(e); process.exit(1); });
