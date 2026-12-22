CREATE TABLE users (
  id TEXT PRIMARY KEY,
  username TEXT NOT NULL,
  username_lower TEXT NOT NULL UNIQUE,
  display_name TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'player' CHECK (role IN ('player', 'developer')),
  status_text TEXT,
  avatar TEXT NOT NULL DEFAULT 'avatar-01',
  background TEXT NOT NULL DEFAULT 'bg-01',
  accent_color TEXT NOT NULL DEFAULT '#FFB72B',
  frame TEXT NOT NULL DEFAULT 'frame-none',
  featured_game_id TEXT,
  favorite_achievement TEXT,
  showcase_order TEXT NOT NULL DEFAULT '[]',
  privacy_profile TEXT NOT NULL DEFAULT 'public' CHECK (privacy_profile IN ('public', 'friends', 'private')),
  privacy_activity TEXT NOT NULL DEFAULT 'friends' CHECK (privacy_activity IN ('public', 'friends', 'private')),
  privacy_friends TEXT NOT NULL DEFAULT 'friends' CHECK (privacy_friends IN ('public', 'friends', 'private')),
  privacy_achievements TEXT NOT NULL DEFAULT 'public' CHECK (privacy_achievements IN ('public', 'friends', 'private')),
  presence_mode TEXT NOT NULL DEFAULT 'online' CHECK (presence_mode IN ('online', 'away', 'busy', 'invisible')),
  created_at TEXT NOT NULL
);

CREATE TABLE recovery_codes (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  code_hash TEXT NOT NULL,
  PRIMARY KEY (user_id, code_hash)
) WITHOUT ROWID;

CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  device_id TEXT NOT NULL,
  device_name TEXT NOT NULL,
  access_hash TEXT NOT NULL UNIQUE,
  access_expires_at TEXT NOT NULL,
  refresh_hash TEXT NOT NULL UNIQUE,
  refresh_expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  last_seen_at TEXT NOT NULL
);
CREATE INDEX sessions_user ON sessions(user_id);
CREATE INDEX sessions_expiry ON sessions(refresh_expires_at);

-- Refresh tokens that were already exchanged. Seeing one again means it leaked.
CREATE TABLE used_refresh_tokens (
  token_hash TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE
) WITHOUT ROWID;
CREATE INDEX used_refresh_session ON used_refresh_tokens(session_id);

CREATE TABLE ws_tickets (
  ticket_hash TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
) WITHOUT ROWID;
CREATE INDEX ws_tickets_session ON ws_tickets(session_id);

CREATE TABLE rate_limits (
  key TEXT PRIMARY KEY,
  count INTEGER NOT NULL,
  resets_at INTEGER NOT NULL
) WITHOUT ROWID;
CREATE INDEX rate_limits_reset ON rate_limits(resets_at);

CREATE TABLE audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL,
  actor_id TEXT,
  action TEXT NOT NULL,
  target TEXT,
  detail TEXT
);
CREATE INDEX audit_logs_at ON audit_logs(at);

CREATE TABLE games (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  tagline TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'comingSoon' CHECK (status IN ('comingSoon', 'released', 'beta')),
  release_date TEXT,
  free INTEGER NOT NULL DEFAULT 1,
  published INTEGER NOT NULL DEFAULT 1,
  cloud_saves INTEGER NOT NULL DEFAULT 1,
  art TEXT NOT NULL,
  screenshots TEXT NOT NULL,
  genres TEXT NOT NULL,
  input TEXT NOT NULL,
  requirements TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE builds (
  build_id TEXT PRIMARY KEY,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  version TEXT NOT NULL,
  released_at TEXT NOT NULL,
  size INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  release TEXT NOT NULL,
  achievements TEXT NOT NULL,
  content_key_id TEXT NOT NULL,
  content_key TEXT NOT NULL,
  package_url TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX builds_game ON builds(game_id, created_at);

-- The live build of a channel is the newest row whose publish_at has passed.
CREATE TABLE channel_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  channel TEXT NOT NULL,
  build_id TEXT NOT NULL REFERENCES builds(build_id) ON DELETE CASCADE,
  publish_at TEXT NOT NULL,
  announced INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX channel_history_lookup ON channel_history(game_id, channel, publish_at);
CREATE INDEX channel_history_build ON channel_history(build_id);

-- Every achievement that any build has declared, so reports stay valid across versions.
CREATE TABLE game_achievements (
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  id TEXT NOT NULL,
  max_progress INTEGER NOT NULL,
  PRIMARY KEY (game_id, id)
) WITHOUT ROWID;

CREATE TABLE entitlements (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  source TEXT NOT NULL CHECK (source IN ('claim', 'code')),
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, game_id)
) WITHOUT ROWID;

CREATE TABLE redeem_codes (
  code_hash TEXT PRIMARY KEY,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  redeemed_by TEXT,
  redeemed_at TEXT
) WITHOUT ROWID;

CREATE TABLE news (
  id TEXT PRIMARY KEY,
  game_id TEXT REFERENCES games(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('news', 'patch')),
  title TEXT NOT NULL,
  summary TEXT NOT NULL,
  body TEXT NOT NULL,
  art TEXT,
  published_at TEXT NOT NULL,
  announced INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX news_published ON news(published_at);

CREATE TABLE launcher_updates (
  channel TEXT PRIMARY KEY,
  version TEXT NOT NULL,
  envelope TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE user_achievements (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  id TEXT NOT NULL,
  progress INTEGER NOT NULL,
  unlocked_at TEXT,
  PRIMARY KEY (user_id, game_id, id)
) WITHOUT ROWID;
CREATE INDEX user_achievements_game ON user_achievements(game_id, id);

CREATE TABLE play_sessions (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  id TEXT NOT NULL,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  started_at TEXT NOT NULL,
  ended_at TEXT NOT NULL,
  seconds INTEGER NOT NULL,
  PRIMARY KEY (user_id, id)
) WITHOUT ROWID;
CREATE INDEX play_sessions_ended ON play_sessions(ended_at);

CREATE TABLE playtime (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  seconds INTEGER NOT NULL,
  last_played_at TEXT NOT NULL,
  PRIMARY KEY (user_id, game_id)
) WITHOUT ROWID;
CREATE INDEX playtime_game ON playtime(game_id);

-- A trigger makes the total change only when the idempotent insert really added a row.
CREATE TRIGGER play_sessions_total AFTER INSERT ON play_sessions
BEGIN
  INSERT INTO playtime (user_id, game_id, seconds, last_played_at)
  VALUES (NEW.user_id, NEW.game_id, NEW.seconds, NEW.ended_at)
  ON CONFLICT (user_id, game_id) DO UPDATE SET
    seconds = seconds + excluded.seconds,
    last_played_at = max(last_played_at, excluded.last_played_at);
END;

-- data is base64 text: D1 returns BLOBs as arrays of numbers, which is slow at this size.
CREATE TABLE save_versions (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
  slot TEXT NOT NULL,
  version INTEGER NOT NULL,
  size INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  modified_at TEXT NOT NULL,
  device_name TEXT NOT NULL,
  summary TEXT,
  created_at TEXT NOT NULL,
  data TEXT NOT NULL,
  PRIMARY KEY (user_id, game_id, slot, version)
);

CREATE TABLE friendships (
  user_a TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  user_b TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_a, user_b),
  CHECK (user_a < user_b)
) WITHOUT ROWID;
CREATE INDEX friendships_b ON friendships(user_b);

CREATE TABLE friend_requests (
  id TEXT PRIMARY KEY,
  from_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  to_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  CHECK (from_id <> to_id)
);
CREATE UNIQUE INDEX friend_requests_pair ON friend_requests(min(from_id, to_id), max(from_id, to_id));
CREATE INDEX friend_requests_from ON friend_requests(from_id);
CREATE INDEX friend_requests_to ON friend_requests(to_id);

CREATE TABLE blocks (
  blocker_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  blocked_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  PRIMARY KEY (blocker_id, blocked_id)
) WITHOUT ROWID;
CREATE INDEX blocks_blocked ON blocks(blocked_id);

CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_a TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  user_b TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  from_id TEXT NOT NULL,
  text TEXT NOT NULL,
  sent_at TEXT NOT NULL
);
CREATE INDEX messages_pair ON messages(user_a, user_b, id);
CREATE INDEX messages_b ON messages(user_b);
CREATE INDEX messages_sent ON messages(sent_at);
