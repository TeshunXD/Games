import { DurableObject } from 'cloudflare:workers';
import { GAME_ID, type Env } from './lib';

export interface Presence { state: string; gameId: string | null; text: string | null }
interface Attachment extends Presence { userId: string; sessionId: string; at: number; windowStart: number; count: number }

export const OFFLINE: Presence = { state: 'offline', gameId: null, text: null };
const CLIENT_STATES = ['online', 'away', 'busy', 'inLauncher', 'playing'];

/** What the account's own presence mode lets others see. */
export function applyMode(mode: string, p: Presence | undefined): Presence {
  if (!p || mode === 'invisible') return OFFLINE;
  if ((mode === 'away' || mode === 'busy') && p.state !== 'playing') return { ...p, state: mode };
  return p;
}

/** One instance for the whole service. The open sockets are the only presence state, so nothing goes stale. */
export class Hub extends DurableObject<Env> {
  async fetch(request: Request): Promise<Response> {
    const userId = request.headers.get('x-user-id')!, sessionId = request.headers.get('x-session-id')!;
    const { 0: client, 1: server } = new WebSocketPair();
    const open = this.sockets(userId);
    if (open.length >= 5) open[0].close(4000, 'too many connections');
    this.ctx.acceptWebSocket(server, [userId]);
    server.serializeAttachment({ userId, sessionId, state: 'online', gameId: null, text: null, at: Date.now(), windowStart: 0, count: 0 } satisfies Attachment);
    this.ctx.waitUntil(this.publish(userId));
    return new Response(null, { status: 101, webSocket: client });
  }

  async webSocketMessage(ws: WebSocket, data: string | ArrayBuffer): Promise<void> {
    const a = ws.deserializeAttachment() as Attachment, now = Date.now();
    if (now - a.windowStart > 10_000) { a.windowStart = now; a.count = 0; }
    a.count++;
    ws.serializeAttachment(a);
    if (a.count > 30 || typeof data !== 'string' || data.length > 2000) return ws.close(1008, 'policy violation');
    let m: any;
    try { m = JSON.parse(data); } catch { return ws.close(1007, 'invalid JSON'); }
    if (m?.t !== 'presence' || !CLIENT_STATES.includes(m.state)) return;
    a.state = m.state;
    a.gameId = m.state === 'playing' && typeof m.gameId === 'string' && GAME_ID.test(m.gameId) ? m.gameId : null;
    a.text = typeof m.text === 'string' && m.text ? m.text.slice(0, 80) : null;
    a.at = now;
    ws.serializeAttachment(a);
    await this.publish(a.userId);
  }

  async webSocketClose(ws: WebSocket): Promise<void> { await this.gone(ws); }
  async webSocketError(ws: WebSocket): Promise<void> { await this.gone(ws); }

  async send(userIds: string[], message: object): Promise<void> {
    const text = JSON.stringify(message);
    for (const id of userIds) for (const ws of this.sockets(id)) try { ws.send(text); } catch { /* closing */ }
  }

  async states(userIds: string[]): Promise<Record<string, Presence>> {
    const out: Record<string, Presence> = {};
    for (const id of userIds) { const p = this.current(id); if (p) out[id] = p; }
    return out;
  }

  /** Closes the sockets of one session, or of every session of the user except `keep`. */
  async kick(userId: string, only: { sessionId?: string; keep?: string } = {}): Promise<void> {
    for (const ws of this.sockets(userId)) {
      const { sessionId } = ws.deserializeAttachment() as Attachment;
      if (only.sessionId ? sessionId === only.sessionId : sessionId !== only.keep) ws.close(4001, 'session ended');
    }
    await this.publish(userId);
  }

  /** Sends the visible presence of a user to the friends who are connected. */
  async publish(userId: string, without?: WebSocket): Promise<void> {
    const [user, friends] = await this.env.DB.batch<any>([
      this.env.DB.prepare('SELECT presence_mode AS mode, privacy_activity AS activity FROM users WHERE id = ?').bind(userId),
      this.env.DB.prepare('SELECT user_b AS id FROM friendships WHERE user_a = ?1 UNION ALL SELECT user_a FROM friendships WHERE user_b = ?1').bind(userId),
    ]);
    const row = user.results[0];
    if (!row) return;
    const visible = row.activity === 'private' ? OFFLINE : applyMode(row.mode, this.current(userId, without));
    await this.send(friends.results.map(f => f.id), { t: 'presence', userId, ...visible });
  }

  private sockets(userId: string) { return this.ctx.getWebSockets(userId).filter(ws => ws.readyState === WebSocket.OPEN); }

  private current(userId: string, without?: WebSocket): Presence | undefined {
    const all = this.sockets(userId).filter(ws => ws !== without).map(ws => ws.deserializeAttachment() as Attachment);
    const best = all.sort((a, b) => Number(b.state === 'playing') - Number(a.state === 'playing') || b.at - a.at)[0];
    return best && { state: best.state, gameId: best.gameId, text: best.text };
  }

  private gone(ws: WebSocket) { return this.publish((ws.deserializeAttachment() as Attachment).userId, ws); }
}
