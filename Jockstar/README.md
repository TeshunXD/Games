# Jockstar Launcher

A native Windows and Linux launcher for my own Scratch and TurboWarp games. Players install one program, make an account, download a game, and press Play. They do not need Scratch, TurboWarp, or Node.js.

| Part | Folder |
|---|---|
| Launcher (WinUI 3) | `src/Jockstar.Launcher` |
| Core: packages, downloads, licenses, sync | `src/Jockstar.Core` |
| Player: the game window | `src/Jockstar.Player` |
| Linux parts of the launcher and the player | `src/Jockstar.Launcher.Linux`, `src/Jockstar.Player.Linux` |
| Updater | `src/Jockstar.Updater` |
| Jockstar Studio, packager, command line | `studio` |
| TurboWarp extension for games | `sdk` |
| Server (Cloudflare Worker) | `backend` |
| Games | `games` |

`docs/CONTRACTS.md` holds the architecture, the package format, and the API. `SECURITY.md` holds the threat model. `PROJECT_STATE.md` says what works.

## Linux

```
sudo apt install git curl xz-utils libwebkit2gtk-4.1-0
git clone --depth 1 -b claude/practical-ramanujan-n521fh https://github.com/TeshunXD/Games
cd Games/Jockstar
./jockstar
```

The first start gets Node.js and .NET into `.tools/` when your PC does not have them, builds the launcher, and starts the local server with the games. Later, `./jockstar` starts it again. To update, run `git pull` and `./jockstar`. For Fedora and Arch, the script prints the package name of WebKitGTK.

The Linux launcher uses the same interface code as Windows, through Uno Platform. It has no tray icon, no start at sign-in, and no updater. The game window uses WebKitGTK.

## Get the Windows installer

GitHub, Actions, **Jockstar**, newest run, artifact **JockstarSetup**. It holds `JockstarSetup.exe`, checksums, and version information. Builds are unsigned until a code signing certificate is added, so Windows SmartScreen warns about them.

## Try it on your Windows PC

Until a server is deployed, the launcher needs the local one. You need [Node.js 22](https://nodejs.org).

```
git clone -b claude/practical-ramanujan-n521fh https://github.com/TeshunXD/Games
cd Games/Jockstar
npm ci --prefix backend
npm ci --prefix studio
node scripts/dev.mjs
```

This starts the server, publishes the games in `games/`, points the installed launcher at your PC, and opens Jockstar Studio. Keep the window open while you play. Then start Jockstar Launcher and make an account.

## Publish a game

1. In Studio, press **New** and fill in the page, art, and achievements.
2. **Project**: import the `.sb3`. Studio lists the extensions and problems.
3. **Builds**: enter a version and notes, build, and test.
4. Publish the build to a channel.

Keep the SB3 files of new games out of this repository, because it is public. For achievements and saves, see `sdk/README.md`.

## Go live

1. Make the real keys on your own PC: `npx tsx src/cli.ts keygen` in the `studio` folder. Back up the key folder. Never commit it.
2. Deploy `backend` with the steps in `backend/README.md`. The Worker and D1 fit the free plan. R2 needs billing details, so host the encrypted `.jgame` files on another HTTPS host (for example GitHub Releases) and publish with that address.
3. Put the server address in `config/launcher.json` and the public keys in `config/trust.json`. Push. The next installer uses them.
4. For signed installers, add the repository secrets `JOCKSTAR_SIGN_PFX` (base64) and `JOCKSTAR_SIGN_PASSWORD`.

## Tests

```
dotnet test tests/Jockstar.Core.Tests
npm test --prefix backend
npm test --prefix studio
```

`tests/Jockstar.E2E` drives the installed launcher on Windows. CI runs it for each push.
