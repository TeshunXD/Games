# Jockstar API

Cloudflare Worker with D1, one Durable Object (presence and live messages), and optional R2. The API is section 4 of `../docs/CONTRACTS.md`.

## Run locally

```bash
npm install
npm run migrate:local
npm run dev            # http://127.0.0.1:8787, local D1 and R2
npm test               # runs the real worker in workerd
npm run typecheck
```

Local data is in `.wrangler/state`. To use another folder, pass the same one to both: `npm run migrate:local -- --persist-to DIR` and `npm run dev -- --persist-to DIR`.

Settings come from `.dev.vars` (never committed, names in `.dev.vars.example`):

| Name | Value |
|---|---|
| `TRUSTED_KEYS` | The content of `trust.json` on one line, in single quotes |
| `LICENSE_SIGNING_KEY` | Secret. P-256 private key, PKCS8, base64 |
| `LICENSE_KEY_ID` | Its `keyId` in `trust.json` |
| `CONTENT_KEY_KEK` | Secret. `id:base64` of 32 random bytes. To rotate, put a new entry first and keep the old one: `k2:...,k1:...` |
| `DEV_BOOTSTRAP_USERNAME` | This account becomes the first developer the next time it registers, signs in, or refreshes. It has no effect once a developer exists |

## Deploy

1. `npx wrangler d1 create jockstar`, then put the id and `TRUSTED_KEYS` into `env.production` in `wrangler.jsonc`.
2. `npx wrangler d1 migrations apply DB --remote --env production`
3. `npx wrangler deploy --env production`
4. `npx wrangler secret put NAME --env production` for `LICENSE_SIGNING_KEY`, `LICENSE_KEY_ID`, and `CONTENT_KEY_KEK`.
5. Register your own account in the launcher first. Only then set `DEV_BOOTSTRAP_USERNAME` with `secret put` and sign in again. If you set it first, another person could register that name. Delete it afterwards.

Keep a backup of `CONTENT_KEY_KEK`. Without it the stored content keys, and so all licences, are lost.

## Storage and limits

- R2 needs billing enrolment, also for its free allowance, so `env.production` has no buckets. Uploads then answer 501. Use `packageUrl` for packages and https addresses for art. To turn R2 on, create the buckets and copy `r2_buckets` into `env.production`.
- One upload through the worker can have at most 100 MB (Free and Pro plans). For larger packages use `packageUrl` or `npx wrangler r2 object put`.
- Free plan: 100,000 requests a day, 5 million D1 rows read and 100,000 written a day, 500 MB for one database.
- Free plan: 10 ms CPU for each request. The server hash uses 10000 PBKDF2 rounds to fit it. Check sign-in after the first deploy.

An hourly job deletes expired sessions, rate-limit rows, messages after 90 days, old save versions after 180 days (the newest always stays), play session records after 120 days (totals stay), and audit entries after a year.
