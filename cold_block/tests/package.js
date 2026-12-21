#!/usr/bin/env node
// Packages the build as one standalone page: starts by itself, fills the window at 16:9, has a fullscreen button.
//   node package.js [in.sb3] [out.html]     (default: ../builds/Cold_Block.sb3 -> .html next to it)
const fs = require('fs');
const path = require('path');
const { need, build, ROOT } = require('./session');
const Packager = need('@turbowarp/packager');
const JSZip = need('@turbowarp/jszip');

(async () => {
    const inFile = path.resolve(process.argv[2] || build());
    const outFile = path.resolve(process.argv[3] || inFile.replace(/\.sb3$/, '.html'));
    const buf = fs.readFileSync(inFile);
    // the window title follows the game's name in gen/world.py
    const title = /^TITLE = "([^"]+)"/m.exec(fs.readFileSync(path.join(ROOT, 'gen', 'world.py'), 'utf8'))[1].toLowerCase().replace(/\b\w/g, c => c.toUpperCase());
    const stage = JSON.parse(await (await JSZip.loadAsync(buf)).file('project.json').async('string')).targets.find(t => t.isStage);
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
    const result = await p.package();
    fs.writeFileSync(outFile, result.data);
    console.log('packaged', path.relative(process.cwd(), outFile), (result.data.length / 1e6).toFixed(1) + ' MB', '"' + title + '"', o.stageWidth + 'x' + o.stageHeight, o.framerate + ' fps');
})().catch(e => { console.error(e); process.exit(1); });
