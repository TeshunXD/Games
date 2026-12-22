# Jockstar shared contracts (v1)

This file is the single source of truth between components. Change it first, then the code.
JSON is camelCase everywhere. Times are ISO-8601 UTC strings. Binary in JSON is standard base64.

## 1. Components

| Component | Path | Tech |
|---|---|---|
| Launcher (`JockstarLauncher.exe`) | `src/Jockstar.Launcher` | WinUI 3, unpackaged, self-contained, net10.0-windows10.0.19041.0 |
| Core library | `src/Jockstar.Core` | net10.0, no UI. Models, .jgame reader, signing, downloads, install, SQLite, API client |
| Player (`JockstarPlayer.exe`) | `src/Jockstar.Player` | WinForms + WebView2, net10.0-windows |
| Updater (`JockstarUpdater.exe`) | `src/Jockstar.Updater` | net10.0-windows, small WinForms progress window |
| Packager + Studio | `studio/` | Node 22, TypeScript run through `tsx`. Runs only on the developer's machine |
| Game SDK extension | `sdk/jockstar-extension.js` | TurboWarp unsandboxed extension |
| Backend | `backend/` | Cloudflare Worker + D1 + R2 (optional), run locally with `wrangler dev` |
| Games metadata | `games/<slug>/` | `game.json`, art, achievements icons. SB3 path may point outside |

## 2. Package `.jgame` format 1

```
magic      8 bytes  "JGAME\0\0\1"
headerLen  u32 LE   (max 65536)
header     headerLen bytes UTF-8 JSON, plaintext but authenticated
index      ciphertext + 16-byte GCM tag  (length = header.indexLen, includes the tag)
chunks     each: ciphertext + 16-byte GCM tag, back to back, until end of file
```
Header: `{format:1, gameId, buildId, version, keyId, noncePrefix (4 bytes b64), chunkSize, chunkCount, indexLen}`
- `chunkSize` is plaintext bytes per chunk (default 1048576, max 8388608). 
- AES-256-GCM. A fresh random 32-byte key for every build. Nonce = noncePrefix(4) || u64 BE counter. Index uses counter 0. Chunk i (0-based) uses counter i+1.
- AAD = SHA-256(magic||headerLen||header) || u64 BE counter. So header, order and position are all authenticated.
- Index plaintext is brotli-compressed JSON: `{files:[{path, size, sha256(hex, of the uncompressed content), compression:"br"|"none", firstChunk, chunkCount, storedSize}], chunks:[storedPlainLen...]}`. A file never shares a chunk with another file.
  `storedSize` is the length after compression. Chunk offsets follow from the chunk lengths (`len+16` each).
- Readers reject: wrong magic, header over limit, chunk count or sizes that do not add up exactly to the file length, duplicate or unsafe paths (absolute, `..`, backslash, drive), tag failures, sha256 mismatch.
- Entry document is `index.html`. Contents are the TurboWarp Packager `zip` target output, plus `jockstar/config.json` (the runtime config).

## 3. Signed envelope

`{keyId, alg:"ES256", payload:<base64 of UTF-8 JSON>, signature:<base64 IEEE-P1363 64 bytes over the payload bytes>}`
Every payload carries a `type`, and the verifier must check it: `release`, `license`, `launcher-update`.
Trust store: `trust.json` = `{keys:[{keyId, usage:["release"|"license"|"launcher-update"], spki:<base64>}]}`. A key is valid only for its usages.

### Release payload
```
{type:"release", gameId, buildId, version, channel, releasedAt, notes,
 package:{fileName, size, sha256(hex), blockSize:4194304, blocks:[sha256 hex...]},
 runtime:{stageWidth, stageHeight, framerate, interpolation, turbo, highQualityPen, resizeMode:"preserve-ratio"|"integer"|"stretch", fullscreenDefault, startMode:"auto"|"flag", mouseLock, gamepad, allowNetwork:false, permissions:["achievements","saves","profile","presence"]},
 achievements:[{id,name,description,icon,iconLocked,hidden,maxProgress}]}
```
### License payload
`{type:"license", licenseId, userId, deviceId, gameId, buildId, keyId, contentKeySha256, issuedAt, offlineUntil}`
The response also holds `contentKey` (base64, never logged). The client checks its SHA-256 against the signed license. It stores both with DPAPI CurrentUser.
Offline policy: a license works offline until `offlineUntil` (30 days), and the launcher renews it when it is online and under 20 days remain. Clock rollback: reject if now < issuedAt - 1 day.

### Launcher update payload
`{type:"launcher-update", version, channel, releasedAt, notes, url, fileName, size, sha256}` The artifact is the signed installer `JockstarSetup.exe`. The updater verifies it and runs it with `/VERYSILENT /UPDATE=1`.

## 4. HTTP API (base `<server>/v1`)

Auth: `Authorization: Bearer <access>`. Access token lives 15 min, the refresh token 30 days and rotates on each use (reuse of an old one revokes the session).
Errors: `{error:{code, message}}` with a correct HTTP status. Lists are paged as `{items:[], nextCursor}`.
Password handling: the client sends `authKey` = base64(PBKDF2-HMAC-SHA256(password, salt = "jockstar:v1:"+username lowercased, 600000 iterations, 32 bytes)). The server hashes it again with a random salt (PBKDF2 10000, which fits the free Workers CPU limit). The server never sees the password. Usernames: `^[a-zA-Z0-9_]{3,20}$`, unique without case, permanent.

| Method and path | Body -> Response |
|---|---|
| GET /health | -> `{ok, time, version}` |
| POST /auth/register | `{username, displayName, authKey, deviceId, deviceName}` -> Session + `recoveryCodes:[8 strings]` |
| POST /auth/login | `{username, authKey, deviceId, deviceName}` -> Session |
| POST /auth/recover | `{username, recoveryCode, newAuthKey, deviceId, deviceName}` -> Session (revokes other sessions) |
| POST /auth/refresh | `{refreshToken}` -> Session |
| POST /auth/logout | -> 204 |
| POST /auth/password | `{authKey, newAuthKey}` -> 204 |
| GET /auth/sessions, DELETE /auth/sessions/{id} | `{items:[{id, deviceName, createdAt, lastSeenAt, current}]}` / 204 |
| GET /me, PATCH /me, DELETE /me (body `{authKey}`) | Profile. PATCH fields: displayName, statusText, avatar, background, accentColor, frame, featuredGameId, favoriteAchievement `{gameId,id}`, showcaseOrder, privacy, presenceMode |
| GET /users/{username} | -> Profile (privacy enforced, hidden parts are null) |
| GET /users?q= | -> `{items:[UserSummary]}` prefix search, min 2 chars |
| GET /games | -> `{items:[Game]}` published games only |
| GET /games/{id}/releases?channel=stable | -> `{items:[Envelope]}` newest first (type release) |
| GET /games/{id}/builds/{buildId}/package | the bytes. Supports Range, ETag. Needs an entitlement |
| GET /assets/{key} | public art. Long cache |
| POST /games/{id}/claim | -> 204 adds a free game to the account |
| POST /redeem | `{code}` -> `{gameId}` |
| POST /games/{id}/builds/{buildId}/license | `{deviceId}` -> `{license:Envelope, contentKey}` |
| GET /news?gameId= | -> `{items:[News]}` |
| GET /me/achievements?gameId= , GET /users/{username}/achievements?gameId= | -> `{items:[{gameId,id,progress,unlockedAt}]}` |
| PUT /me/achievements | `{items:[{gameId,id,progress,unlockedAt}]}` -> merged items. Merge = max progress, earliest unlock. Client-reported |
| GET /games/{id}/achievement-stats | -> `{players, items:[{id, percent}]}` |
| POST /me/play-sessions | `{id(uuid, idempotent), gameId, startedAt, endedAt, seconds}` -> 204 |
| GET /me/playtime | -> `{items:[{gameId, seconds, lastPlayedAt}]}` |
| GET /saves/{gameId} | -> `{items:[{slot, version, size, sha256, modifiedAt, deviceName, summary}]}` |
| GET /saves/{gameId}/{slot}?version= | -> `{...meta, data:<b64>}` |
| PUT /saves/{gameId}/{slot} | `{baseVersion, data, sha256, modifiedAt, deviceName, summary}` -> meta, or 409 `save_conflict` + `{current: meta}`. Max 512 KiB, keeps 5 versions |
| GET /friends | -> `{friends:[UserSummary+presence], incoming:[{id,user}], outgoing:[{id,user}], blocked:[UserSummary]}` |
| POST /friends/requests `{username}` ; POST /friends/requests/{id}/accept or /decline ; DELETE /friends/requests/{id} ; DELETE /friends/{userId} ; PUT and DELETE /blocks/{userId} | 201/204 |
| GET /messages/{userId}?cursor= , POST /messages/{userId} `{text}` | -> `{items:[{id, fromUserId, text, sentAt}]}` newest first / item. Friends only |
| GET /ws (Bearer or `?ticket=` from POST /ws-ticket) | WebSocket. Client sends `{t:"presence", state, gameId, text}`. Server sends `{t:"presence", userId, state, gameId, text}`, `{t:"message", message}`, `{t:"friends"}` (reload the list) |
| GET /launcher/update?channel=&version= | -> Envelope or 204 |

Clarifications: presence is nested as `presence:{state,gameId,text}`. Hidden parts of a profile are absent, and private achievements answer 403. `xp` is the total and `xpForNext` is the total for the next level. PATCH /me: null or absent = unchanged, `""` clears. License `keyId` = buildId. Asset URLs are `/v1/assets/<key>`. The releases list omits rolled-back builds, so its first item is current. A password change signs out the other sessions.

Developer API (role `developer`, checked on the server) under `/dev`: 
PUT /dev/games/{id} (Game fields), POST /dev/assets?name= (binary body -> `{key,url}`), PUT /dev/games/{id}/builds/{buildId}/package (binary, `x-sha256`), 
POST /dev/games/{id}/builds `{release:Envelope, contentKey, packageUrl?}` (the server checks the signature against its trusted release keys; `packageUrl` allows free external hosting of the encrypted file, the package route then answers 302), 
PUT /dev/games/{id}/channels/{channel} `{buildId, publishAt?}` (assign or roll back), GET /dev/games/{id}/builds, PUT/DELETE /dev/news/{id}, PUT /dev/launcher-update, POST /dev/games/{id}/codes `{count}`.
The first developer is made with the `DEV_BOOTSTRAP_USERNAME` worker variable, never through a public route.

Types:
- Session `{accessToken, accessExpiresAt, refreshToken, user:Profile}`
- UserSummary `{id, username, displayName, avatar, accentColor}`; with presence: `state: online|away|busy|offline|inLauncher|playing`, `gameId`, `text`. Invisible is shown as offline.
- Profile = UserSummary + `{statusText, background, frame, level, xp, xpForNext, featuredGameId, favoriteAchievement, showcaseOrder, badges:[{id,name}], stats:{gamesOwned, gamesCompleted, achievements, playSeconds, friends}, privacy:{profile,activity,friends,achievements: "public"|"friends"|"private"}, isDeveloper, presence}`
  avatar, background and frame are ids of built-in originals (`avatar-01`..`avatar-08`, `bg-01`..`bg-06`, `frame-none|gold|steel|ember`).
- Level: xp = 25 per achievement + 100 per completed game + 1 per 6 minutes played. Level n needs 100*n xp more than level n-1.
- Game `{id, slug, title, tagline, description, status:"comingSoon"|"released"|"beta", releaseDate, free, owned, art:{icon,portrait,landscape,hero,logo}, screenshots:[url], genres:[], input:["keyboard","mouse","gamepad"], requirements:{os,cpu,memory,storage}, cloudSaves:bool, latest:{buildId,version,size,releasedAt}|null, achievements:[...as in release]}` Art values are URLs relative to the server base.
- News `{id, gameId|null, kind:"news"|"patch", title, summary, body, art, publishedAt}`

## 5. Launcher <-> Player

`JockstarPlayer.exe --pipe <name>`: the launcher makes a named pipe (current user only, random name), starts the player, and sends one JSON object per line.
Launcher -> Player: `start {gameId, title, packagePath, release:Envelope, license:Envelope, contentKey, trustPath, dataDir, player:{id,displayName}, language, window:{mode:"windowed"|"borderless", width,height}, volume, notificationCorner, toasts:bool}`, `stop {}`.
Player -> Launcher: `hello {pid}`, `state {state:"loading"|"running"|"exited", code}`, `error {code,message}`, `achievement {id, progress, unlocked}`, `presence {text}`, `saved {slot}`.
Every message is `{t:"<name>", ...fields}`.
The player writes achievements and saves through Jockstar.Core stores itself (SQLite in WAL mode), so progress is safe if the launcher is closed. The pipe message is only a notification.
Player shortcuts: F11 or Alt+Enter toggles fullscreen.

## 6. Game page <-> Player bridge

`window.chrome.webview.postMessage({v:1, id, op, args})`; reply message `{v:1, id, ok, result|error}`.
Ops: `init` -> `{player:{id,displayName}, language, achievements:[{id,progress,unlocked}], saves:{key:value}}`, `unlock {id}`, `progress {id,value}`, `save {key,value}`, `clearSave {key}`, `presence {text}`.
The player checks the origin, op, release permissions, that the achievement id exists, and limits: key 64 chars, value 200 KB, total save 512 KB, presence 80 chars, 60 messages/s.
Without a bridge (plain TurboWarp) the extension falls back to in-memory values so projects still run in the editor.
Achievement `id` pattern `^[a-z0-9_-]{1,48}$`. Game id `^[a-z0-9-]{3,40}$`. Build id is a UUID.

## 7. Local data (`%LOCALAPPDATA%\Jockstar`, override with env `JOCKSTAR_DATA`)

`jockstar.db` (SQLite), `launcher.json` (developer override of the shipped `launcher.json`: `{serverUrl, channel}`), `trust.json` (developer override), `saves/<userId>/<gameId>/`, `webview/<gameId>/`, `artcache/`, `logs/`.
Default library folder: `%LOCALAPPDATA%\Jockstar\Games`. An install is `<library>/<gameId>/{package.jgame, release.json, install.json}`. Staging is `<library>/.staging/<gameId>-<buildId>/`. Activation = verify, then rename. The old build is kept as `package.prev.jgame` + `release.prev.json` for rollback until the new build has launched once.
When an override file is active the launcher shows a "DEV" tag next to the connection status.
