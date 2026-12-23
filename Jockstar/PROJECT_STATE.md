# Project state

Version 0.1.0, development. Branch `claude/practical-ramanujan-n521fh`. Architecture and contracts: `docs/CONTRACTS.md`. Build and use: `README.md`. Open work: `TASKS.md`.

## Status

| Stage | State |
|---|---|
| Source written | Yes: launcher, core, player, updater, Studio, SDK, backend, 2 games |
| Compiled | Yes, on Windows (GitHub Actions, `windows-2025`) |
| Linux version | Yes, on Ubuntu 24.04 (x64) with a virtual screen. Not on a real desktop, and not on ARM |
| Installer generated and tested | Yes, silent install, start, and uninstall in CI. Not on a clean consumer PC |
| Digitally signed | **No.** There is no certificate |
| Server deployed | **No.** It runs locally only |

## Test matrix

| Test | Result | Evidence |
|---|---|---|
| 1 First installation | PASS | E2E: silent install, start, register |
| 2 Publish a game (import, package, encrypt, sign, publish) | PASS | Studio tests, `scripts/dev.mjs` in CI |
| 3 Install a game | PASS | E2E |
| 4 Play: keyboard, fullscreen, close, play time | PASS | E2E screenshots |
| 4 Audio | NOT RUN | The CI machine has no sound device |
| 5 Download pause, restart, resume, network loss, bad block | PASS in Core tests, NOT RUN in the interface | `tests/Jockstar.Core.Tests` |
| 6 Update, failed update, rollback | PASS in Core tests, NOT RUN in the interface | same |
| 7 Package security | PASS | Core, Studio, and backend tests, E2E |
| 8 Achievements and saves | PASS in Core against the real server, NOT RUN in the interface | `LiveTests` (needs a running server, skipped in CI) |
| 9 Uninstall a game, keep saves | PASS in Core tests, NOT RUN in the interface | same |
| 10 Clean Windows machine | NOT RUN | The WebView2 install step is untested, because CI has it already |
| Updater program (`JockstarUpdater.exe`) | NOT RUN | Only the launcher side has tests |
| Tray, taskbar progress, snap layouts, 125 to 200 percent scaling, screen reader | NOT RUN | |
| Friends, chat, save conflict, launcher update in the interface | NOT RUN with a server | Seen with fixture data only |
| Linux: start from a fresh clone, register, install, play, fullscreen, achievement, stop, close, restart | PASS | Run by hand on a virtual screen, both games |
| Linux: sound, gamepad, graphics card drawing, file dialogs, desktop shortcut, Wayland, Fedora, Arch, ARM | NOT RUN | |

Measured in CI: 1.7 s from start to a usable library, 1.7 percent of one core when idle, 60 MB private memory. On Linux: 3.9 s for `./jockstar` with its server, 450 MB resident memory (software drawing).

## Decisions

- Each build has its own key, so an update downloads the full package. Chunk reuse between builds would need shared keys.
- Studio is a local web tool on the developer PC. SB3 files and signing keys never go to the server.
- The password is stretched on the client (600000 rounds), because the free Workers plan allows only 10 ms CPU.
- R2 needs billing details. Encrypted packages can be on any HTTPS host.
- A new package goes live only after full verification. The old one stays until the new one ran once.

- The Linux launcher compiles the Windows interface code through Uno Platform. Only `src/Jockstar.Launcher.Linux` and `src/Jockstar.Player.Linux` differ. `LINUX` marks the few differences in shared files.

## CI

`jockstar.yml` tests, builds, makes the installer, and drives the installed launcher. `jockstar-ui.yml` renders each page with fixture data. A push while a run waits replaces the waiting run.
