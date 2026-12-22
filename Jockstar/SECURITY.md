# Security and threat model

## What the .jgame format protects

| Threat | Protection |
|---|---|
| A person opens the download with a zip tool, Scratch, or a TurboWarp unpackager | The file is AES-256-GCM ciphertext. It holds no SB3, zip, or HTML. |
| A person finds the names of sprites, sounds, or scripts in the file | The file index is encrypted. Only the game id, build id, version, and sizes are readable. |
| A person changes a package, or swaps, moves, or cuts chunks | Each chunk is authenticated together with the header and its position. The signed release also holds the SHA-256 of each 4 MiB block. |
| A person puts up a false release or launcher update | The launcher accepts only ES256 signatures from `trust.json`, and each key has fixed usages. |
| One key leaks | Each build has its own random key. A leaked key opens one build only. |
| A person without the game asks for the key | The server checks the entitlement and signs a license for one user, device, and build. |
| A person copies the license folder to another PC | The key is stored with Windows DPAPI for the present Windows user. |

## What it cannot protect

The game must be decrypted to run. A skilled person who owns the game can read the memory of the player process, attach a debugger, or change the launcher files on their own PC. They can then rebuild the project. No client-side system prevents this, and Jockstar does not claim that it does. The goal is to stop casual extraction and re-uploads.

- Sound and image data is decoded by WebView2 (Chromium). The player serves content with `no-store`, but the operating system can write process memory to the page file or to a crash dump.
- `trust.json` and `launcher.json` can be overridden in the user's data folder for development. A person can therefore make their own launcher trust their own server. This does not give access to the keys of the real server.
- Achievements and play time are reported by the client. A person can falsify their own. Do not use them for prizes.
- A game that is already public stays public. **`builds/` in this public repository holds the Grand Seas SB3 and HTML files, and `gen/` holds its generator.** Encryption gives no protection to Grand Seas while those files are public, and the git history keeps old copies.

There is no kernel driver, code injection, anti-debugging, hidden service, or hardware fingerprint. The device id is a random number.

## Keys

| Key | Where | Rotation |
|---|---|---|
| Release signing | Developer PC, `~/.jockstar/keys`, never in git | Add the new public key to `trust.json`, ship a launcher, then sign with the new key. Remove the old key after all games are signed again. |
| Launcher update signing | Developer PC, a separate key | As above. Keep a second offline key in `trust.json`, because a lost key stops updates. |
| License signing | Worker secret `LICENSE_SIGNING_KEY` | As above. Online clients get new licenses automatically. |
| Content key encryption (KEK) | Worker secret `CONTENT_KEY_KEK` | Stored keys carry a KEK id. Encrypt them again, then remove the old KEK. |
| Content key | One for each build, encrypted in D1 | Publish a new build. |

If a release key leaks: remove it from `trust.json`, ship a launcher update, sign all current releases with a new key.

## Offline policy

A license works for 30 days without a connection. The launcher renews it when it is online and fewer than 20 days remain. A clock that is set back before the issue date is refused.

## Report a problem

Open a private security advisory on the GitHub repository. Do not open a public issue.
