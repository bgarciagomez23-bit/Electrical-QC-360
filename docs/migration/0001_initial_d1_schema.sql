-- ELECTRICAL QC 360 — D1 schema proposal
-- Staging only. This migration defines tables; it does not import or alter Firebase data.
-- Apply only to a newly created Cloudflare D1 staging database.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS records (
  collection TEXT NOT NULL,
  record_id TEXT NOT NULL,
  payload_json TEXT NOT NULL CHECK (json_valid(payload_json)),
  revision INTEGER NOT NULL DEFAULT 1,
  updated_at TEXT NOT NULL,
  deleted_at TEXT,
  PRIMARY KEY (collection, record_id)
);

CREATE INDEX IF NOT EXISTS idx_records_collection_updated
  ON records (collection, updated_at);

CREATE INDEX IF NOT EXISTS idx_records_updated
  ON records (updated_at);

CREATE TABLE IF NOT EXISTS app_state (
  state_key TEXT PRIMARY KEY,
  payload_json TEXT NOT NULL CHECK (json_valid(payload_json)),
  revision INTEGER NOT NULL DEFAULT 1,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sync_changes (
  cursor INTEGER PRIMARY KEY AUTOINCREMENT,
  collection TEXT NOT NULL,
  record_id TEXT NOT NULL,
  operation TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
  revision INTEGER NOT NULL,
  changed_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sync_changes_cursor
  ON sync_changes (cursor);

CREATE TABLE IF NOT EXISTS users (
  subject TEXT PRIMARY KEY,
  role TEXT NOT NULL CHECK (role IN ('owner', 'viewer')),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS attachments (
  attachment_id TEXT PRIMARY KEY,
  owner_collection TEXT NOT NULL,
  owner_record_id TEXT NOT NULL,
  r2_key TEXT NOT NULL UNIQUE,
  mime_type TEXT NOT NULL,
  byte_size INTEGER NOT NULL CHECK (byte_size >= 0),
  sha256 TEXT NOT NULL,
  created_at TEXT NOT NULL,
  deleted_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_attachments_owner
  ON attachments (owner_collection, owner_record_id);

CREATE TABLE IF NOT EXISTS share_links (
  share_id TEXT PRIMARY KEY,
  r2_key TEXT,
  payload_json TEXT CHECK (payload_json IS NULL OR json_valid(payload_json)),
  created_by TEXT,
  created_at TEXT NOT NULL,
  expires_at TEXT,
  revoked_at TEXT,
  CHECK (r2_key IS NOT NULL OR payload_json IS NOT NULL)
);
