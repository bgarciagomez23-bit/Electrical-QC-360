# Staging package and SQLite preflight — 2026-12-18

## What was prepared

A private offline staging package was generated from the preserved JSON export. The package is not committed to GitHub because it contains inspection records and photographs.

- Source file: `ELECTRICAL_QC360_BACKUP_2026-12-18 (1).json`
- Source SHA-256: `040d57c9fa25b66f183946039df1da4d2d1e3f342049bbc602775f8db1fbcb17`
- Source bytes: 1,286,188
- Record rows: 267
- Application state rows: 13
- Extracted JPEG attachments: 12
- Decoded attachment bytes: 867,734
- Empty source collections retained: tests, ncs, materials, releases, assets

## Package contents

- `records.ndjson`: entity records with deterministic migration-only IDs where the source lacked an ID.
- `app_state.ndjson`: all 13 application-state keys preserved as JSON values.
- `attachments_manifest.json`: source field path, MIME type, decoded size, SHA-256 and package-relative file path.
- `attachments/`: extracted JPEG files.
- `package_manifest.json`: source and generated-file hashes, counts, export timestamp and safety flags.

The original JSON is not changed. The source payload is reconstructed by replacing attachment markers with the exact original data URI values. A full canonical round-trip comparison passed across all 28 store keys.

## Local SQLite compatibility preflight

The proposed SQL schema was applied to a newly created local SQLite database (SQLite is the database engine family used by D1). The package loader inserted and verified:

| Table | Rows |
|---|---:|
| records | 267 |
| app_state | 13 |
| attachments | 12 |

All 12 extracted files passed byte-length and SHA-256 verification. Attachment ownership resolved to:
- inspections: 1
- equipmentSurvey: 7
- dailyReports: 4

**Important:** this is a local SQLite compatibility preflight, not a Cloudflare D1 deployment. No Cloudflare resources were created, no D1 database was accessed, no R2 upload occurred, and no Firebase calls or writes occurred.

## Required next actions before any production cutover

1. Create a Cloudflare D1 staging database and R2 staging bucket under the owner's Cloudflare account.
2. Apply the reviewed schema to D1 staging only.
3. Upload the 12 verified JPEGs to R2 staging and verify remote object size/checksum.
4. Import the NDJSON package idempotently; compare counts and canonical payload hashes.
5. Deploy a staging-only Worker with authenticated owner/viewer authorization.
6. Test read/write, retry/idempotency, conflict handling, offline recovery, and PC/tablet/mobile behavior.
7. Keep Firebase active and untouched until owner-approved acceptance and rollback validation.

The private package ZIP is delivered separately in the conversation. It must not be committed to this public repository.
