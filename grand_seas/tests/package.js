#!/usr/bin/env node
// Package a build as a standalone game page with the TurboWarp packager: one .html file that starts by itself,
// fills the browser window (16:9, letterboxed on other shapes), has a fullscreen button and no TurboWarp editor UI.
//   node package.js [in.sb3] [out.html]     (defaults: newest builds/*.sb3 -> same name .html)
const fs = require('fs');
const path = require('path');
const Packager = require('@turbowarp/packager');
const JSZip = require('@turbowarp/jszip');
const { latestBuild } = require('./harness');

(async () => {
    const inFile = path.resolve(process.argv[2] || latestBuild());
    const outFile = path.resolve(process.argv[3] || inFile.replace(/\.sb3$/, '.html'));
    const buf = fs.readFileSync(inFile);

    // the project's own TurboWarp settings (stage size, FPS, clones, interpolation) from its config comment
    const json = JSON.parse(await (await JSZip.loadAsync(buf)).file('project.json').async('string'));
    const comment = Object.values(json.targets.find(t => t.isStage).comments || {}).find(c => /_twconfig_/.test(c.text));
    const cfg = comment ? JSON.parse(comment.text.slice(comment.text.indexOf('{'), comment.text.lastIndexOf('}') + 1)) : {};

    const project = await Packager.loadProject(buf);
    const p = new Packager.Packager();
    p.project = project;
    const o = p.options;
    o.stageWidth = cfg.width || 480; o.stageHeight = cfg.height || 360;
    o.framerate = cfg.framerate || 30; o.interpolation = !!cfg.interpolation; o.turbo = !!cfg.turbo; o.highQualityPen = !!cfg.hq;
    if (cfg.runtimeOptions) { o.maxClones = cfg.runtimeOptions.maxClones; o.fencing = !!cfg.runtimeOptions.fencing; o.miscLimits = !!cfg.runtimeOptions.miscLimits; }
    o.resizeMode = 'preserve-ratio';
    o.autoplay = true;                                    // no green-flag screen: it boots straight into the game
    o.controls.fullscreen.enabled = true;
    o.appearance.background = '#0b1d33';
    o.appearance.accent = '#ffd34d';
    o.loadingScreen.text = 'Loading...';
    o.app.windowTitle = 'Grand Seas';
    o.app.packageName = 'grand-seas';
    const result = await p.package();
    fs.writeFileSync(outFile, result.data);
    console.log('packaged', path.relative(process.cwd(), outFile), (result.data.length / 1e6).toFixed(1) + ' MB',
        o.stageWidth + 'x' + o.stageHeight, o.framerate + ' fps', o.interpolation ? 'interpolated' : '');
})().catch(e => { console.error(e); process.exit(1); });
