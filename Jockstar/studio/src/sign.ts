import { createPrivateKey, createPublicKey, generateKeyPairSync, randomBytes, sign, verify, type KeyObject } from 'node:crypto';
import { existsSync } from 'node:fs';
import { chmod, mkdir, readFile, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';

export type Usage = 'release' | 'license' | 'launcher-update';
export interface Envelope { keyId: string; alg: 'ES256'; payload: string; signature: string }
export interface TrustKey { keyId: string; usage: Usage[]; spki: string }
export interface TrustStore { keys: TrustKey[] }
export interface SigningKey { keyId: string; key: KeyObject }

export function signEnvelope(payload: { type: Usage } & Record<string, unknown>, signer: SigningKey): Envelope {
  const bytes = Buffer.from(JSON.stringify(payload), 'utf8');
  const signature = sign('sha256', bytes, { key: signer.key, dsaEncoding: 'ieee-p1363' });
  return { keyId: signer.keyId, alg: 'ES256', payload: bytes.toString('base64'), signature: signature.toString('base64') };
}

export function verifyEnvelope<T = any>(env: Envelope, trust: TrustStore, type: Usage): T {
  const key = trust.keys.find(k => k.keyId === env?.keyId && k.usage.includes(type));
  if (!key || env.alg !== 'ES256') throw new Error(`The ${type} is not signed by a trusted key`);
  const bytes = Buffer.from(env.payload, 'base64'), signature = Buffer.from(env.signature, 'base64');
  const publicKey = createPublicKey({ key: Buffer.from(key.spki, 'base64'), format: 'der', type: 'spki' });
  if (signature.length !== 64 || !verify('sha256', bytes, { key: publicKey, dsaEncoding: 'ieee-p1363' }, signature)) throw new Error(`The ${type} signature is not valid`);
  const payload = JSON.parse(bytes.toString('utf8'));
  if (payload.type !== type) throw new Error(`Expected a signed ${type}, got ${payload.type}`);
  return payload;
}

export function newKeyPair(keyId: string, usage: Usage[]) {
  const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
  const trust: TrustKey = { keyId, usage, spki: publicKey.export({ format: 'der', type: 'spki' }).toString('base64') };
  return { signer: { keyId, key: privateKey } as SigningKey, trust };
}

export const defaultKeyDir = () => process.env.JOCKSTAR_KEYS || join(homedir(), '.jockstar', 'keys');
const KEY_FILE = { release: 'release.key.pem', license: 'license.key.pem', 'launcher-update': 'launcher-update.key.pem' } as const;

export function findRepoRoot(dir: string): string | null {
  for (let d = dir; ; d = join(d, '..')) {
    if (existsSync(join(d, '.git'))) return d;
    if (join(d, '..') === d) return null;
  }
}

/** Makes one key per usage. Private keys stay in `dir`; trust.json holds the public parts. */
export async function generateKeys(dir: string, passphrase?: string): Promise<TrustStore> {
  for (const f of [...Object.values(KEY_FILE), 'trust.json']) if (existsSync(join(dir, f))) throw new Error(`${join(dir, f)} already exists. Keys are never overwritten.`);
  await mkdir(dir, { recursive: true, mode: 0o700 });
  const store: TrustStore = { keys: [] };
  for (const usage of Object.keys(KEY_FILE) as Usage[]) {
    const { signer, trust } = newKeyPair(`${usage}-${randomBytes(4).toString('hex')}`, [usage]);
    const pem = passphrase
      ? signer.key.export({ format: 'pem', type: 'pkcs8', cipher: 'aes-256-cbc', passphrase })
      : signer.key.export({ format: 'pem', type: 'pkcs8' });
    const file = join(dir, KEY_FILE[usage]);
    await writeFile(file, pem, { mode: 0o600, flag: 'wx' });
    await chmod(file, 0o600);
    store.keys.push(trust);
  }
  await writeFile(join(dir, 'trust.json'), JSON.stringify(store, null, 2) + '\n', { flag: 'wx' });
  return store;
}

export async function loadTrust(dir = defaultKeyDir()): Promise<TrustStore> {
  const file = join(dir, 'trust.json');
  if (!existsSync(file)) throw new Error(`No signing keys in ${dir}. Run: tsx src/cli.ts keygen`);
  return JSON.parse(await readFile(file, 'utf8'));
}

export async function loadSigner(usage: Usage, dir = defaultKeyDir(), passphrase = process.env.JOCKSTAR_KEY_PASSPHRASE): Promise<SigningKey> {
  const trust = await loadTrust(dir);
  const pub = trust.keys.find(k => k.usage.includes(usage));
  if (!pub) throw new Error(`trust.json has no ${usage} key`);
  const pem = await readFile(join(dir, KEY_FILE[usage]), 'utf8');
  if (pem.includes('ENCRYPTED') && !passphrase) throw new Error('The private key needs a passphrase. Set JOCKSTAR_KEY_PASSPHRASE.');
  const key = createPrivateKey({ key: pem, format: 'pem', passphrase });
  const spki = createPublicKey(key).export({ format: 'der', type: 'spki' }).toString('base64');
  if (spki !== pub.spki) throw new Error(`The ${usage} private key does not match trust.json`);
  return { keyId: pub.keyId, key };
}
