import { expect, test } from 'vitest';
import { build, server, sha } from './setup';

const s = server({ storage: false });

test('without R2 uploads answer 501 and external files still work', async () => {
  const dev = await s.register('Studio');
  const b = await s.publish(dev, 'hosted', { url: 'https://example.com/hosted.jgame' });
  const other = build('hosted'), headers = { authorization: `Bearer ${dev.session.accessToken}`, 'x-sha256': sha(other.bytes) };
  for (const [method, path] of [['PUT', `/dev/games/hosted/builds/${other.buildId}/package`], ['POST', '/dev/assets?name=a.png']]) {
    const r = await s.raw(path, { method, body: other.bytes, headers });
    expect([r.status, (await r.json() as any).error.code]).toEqual([501, 'storage_unavailable']);
  }
  expect((await s.call('GET', '/assets/none.png')).status).toBe(404);
  await dev.api('POST', '/games/hosted/claim');
  const r = await s.raw(`/games/hosted/builds/${b.buildId}/package`, { headers });
  expect([r.status, r.headers.get('location')]).toEqual([302, 'https://example.com/hosted.jgame']);
});
