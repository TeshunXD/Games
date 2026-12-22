# Top-down games: the owner's preferred style

When the owner asks for a top-down game or scene, use this style by default unless they ask for something else. They saw it in Cold Block (`cold_block/`) and chose it. It does not apply to Grand Seas, which keeps its own vector style.

**Pre-rendered 2D:** a flat 2D game whose pictures are rendered from 3D models in Blender (scripted with `bpy`).

- Render from above with an orthographic camera. Tilt it a little (8.5 degrees at the station, 18 on the streets) so house fronts and walls show.
- Bake realistic light, shadow, weather and wear into the map pictures. Real places, not generic ones: every block looks individually built.
- Cut maps into tiles, with a separate layer for things people and cars pass under. Show only the tiles in view.
- Render people in 16 headings with 8 walk frames, with a light rim and dark outline so they stay readable. Render cars once from straight above and rotate them.
- Smoothness comes first: one update loop, few clones, no work off screen, and picture memory kept in check.
- GTA-like HUD: short objective at the bottom centre with one coloured key word, minimap bottom left, speech always with the speaker's name, real keyboard keys in the prompts.
- Everything upright is solid (poles, trees, people, cars), and nothing passes through anything else.
- References are for type and mood. The art, names and brands are our own.
- Avoid a generic AI-made look. Send the newest progress picture with every update.

How it is built, with the render and export scripts: `cold_block/NOTES.md`. Reuse `cold_block/render/` (`topdown.py`, `blocks.py`, `walkers.py`, `vehicles.py`) for new games.
