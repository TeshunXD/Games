# Jockstar SDK for TurboWarp

`jockstar-extension.js` adds a **Jockstar** block category to your project.

## Add it to a project

1. Open the project in TurboWarp (web or desktop).
2. Extensions > Custom Extension > File, and pick `jockstar-extension.js`.
3. Use the blocks and save the `.sb3`. The extension is stored inside the project.

In the editor the blocks work in memory only, so nothing is kept between runs. In the launcher they use the player's account.
Studio always swaps in the newest version of the extension when it builds a game, and it loads from inside the package. Nothing is downloaded while a game runs.

## Blocks

| Block | Notes |
|---|---|
| connected to Jockstar? | true inside the launcher |
| unlock achievement [ID] | IDs come from the achievements editor in Studio: `a-z 0-9 _ -`, 48 characters at most |
| set achievement [ID] progress to [VALUE] | For achievements with a goal. Progress only goes up, and reaching the goal unlocks it |
| achievement [ID] unlocked? | |
| save game data [KEY] as [VALUE] | Key 64 characters, value 200 KB, 512 KB per game in total |
| read game data [KEY] | Empty when nothing was saved |
| clear game data [KEY] | |
| player display name, player ID | |
| current language | For example `en-US` |
| set rich presence to [TEXT] | Friends see it. 80 characters |

It is safe to run the blocks often: repeated values are not sent again and quick changes are combined.
Read saves once at the start of the game, keep them in variables, and save when something changes.
