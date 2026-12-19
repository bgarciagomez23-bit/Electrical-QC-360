# ELECTRICAL QC 360 — Worker security and API contract

Status: implementation specification for isolated staging; NOT deployed.
Branch: migration/cloudflare-d1-design
Production safety: Firebase remains authoritative and unchanged until a separately approved cutover.

## 1. Security invariants

1. The browser never receives Cloudflare API tokens, D1 credentials, R2 credentials, service secrets, or signing keys.
2. The Worker is the only component allowed to access D1 and R2.
3. Never authorize writes based on a role, owner flag, email, or user ID supplied in request JSON, query parameters, or localStorage.
4. Every protected request must carry an identity token issued by a deliberately selected identity provider. The Worker validates signature, issuer, audience, expiry, and subject server-side.
5. Role lookup is server-side. The authenticated subject is mapped to an active row in `users`; only the pre-provisioned owner subject can mutate application data in the first release. Viewers are read-only.
6. Do not treat Firebase anonymous auth as proof of the application owner. Do not silently reuse anonymous identities as owner credentials.
7. Fail closed: missing/invalid token, unknown subject, inactive user, unavailable role store, or malformed request means no mutation.
8. CORS is an allowlist of the exact staging and later production origins. CORS is not authentication. Validate Origin and use CSRF protection if cookie sessions are selected.
9. Never log bearer tokens, full checklist payloads, photo bytes, personal data, or share secrets.
10. No endpoint in this staging service may write to Firebase.

## 2. Staging-only deployment configuration

Use separate resource names and bindings, for example:
- Worker: `eqc360-api-staging`
- D1: `eqc360-staging`
- R2: `eqc360-attachments-staging`

Use environment-specific bindings and secrets. Do not bind production resources to the staging Worker. The Worker must expose a non-production health response identifying environment and build version, but no secrets or internal configuration.

## 3. Proposed API surface

All endpoints are versioned under `/api/v1`. JSON requests must declare `Content-Type: application/json`; enforce a documented body-size limit before parsing.

### Read operations
- `GET /api/v1/health` — unauthenticated, returns only service status, environment and build version.
- `GET /api/v1/bootstrap` — authenticated; returns the minimum app state and collection metadata needed by the client.
- `GET /api/v1/records?collection=...&cursor=...` — authenticated; validates collection against a server-side allowlist and returns records plus next cursor.
- `GET /api/v1/state` — authenticated; returns app_state values required by the client.
- `GET /api/v1/attachments/:id` — authenticated and authorized; streams the object from private R2. Do not expose a public bucket.

### Mutation operations (owner only)
- `POST /api/v1/records/batch` — validates each collection and record shape, expected revision and idempotency key; applies bounded batch in a D1 transaction.
- `POST /api/v1/state/batch` — owner only; updates state with expected revision and idempotency key.
- `POST /api/v1/attachments` — owner only; validates MIME by file signature, byte size and checksum before storing in private R2 and recording metadata in D1.
- `POST /api/v1/shares` — owner only; creates an unguessable, revocable, optionally expiring read-only share.
- `POST /api/v1/shares/:id/revoke` — owner only; revokes a share.

A viewer may use read endpoints only. All mutation endpoints return 403 for viewers even if the client UI is modified.

## 4. Data integrity and synchronization

- Use a transaction for each logical D1 write batch.
- Require an idempotency key for every mutation. Store key, authenticated subject, request hash and response/result; replaying the same key and request returns the prior result without duplicating rows. Reusing a key with a different request hash returns 409.
- Require expected revision for updates. A stale revision returns 409 with current revision metadata; never silently apply last-write-wins.
- Use logical deletion only; no purge endpoint in the first release.
- Append a `sync_changes` row for each committed record/state mutation. Cursor ordering must be stable and clients must handle repeated page fetches idempotently.
- Preserve source collection names, record ordering where meaningful, nulls, false values, empty arrays, empty collections, observations and checklist state.
- Migration-only synthetic IDs must be deterministic and clearly marked in provenance metadata; never overwrite source IDs.
- Store attachment bytes in private R2. D1 stores object key, owner reference, MIME, byte size and SHA-256. Verify object bytes after upload.
- Share payloads must be immutable snapshots or versioned references; a share must not grant edit access to the source record.

## 5. Input validation and abuse controls

- Enforce request and attachment size ceilings before buffering data.
- Validate collection names, IDs, JSON depth, field lengths and allowed MIME types.
- Reject unexpected fields where they could affect authorization or persistence.
- Rate-limit authentication failures, share creation and attachment uploads.
- Use opaque random share tokens; store only a cryptographic hash of the token in D1. Never use sequential IDs as share secrets.
- Return generic client errors; do not expose SQL, stack traces, bucket keys or identity-provider details.
- Add security headers and a restrictive content security policy at the frontend layer.

## 6. Acceptance tests required before staging sign-off

### Identity and authorization
- No token, malformed token, expired token, wrong issuer/audience: rejected.
- Unknown/inactive subject: rejected.
- Owner can mutate; viewer receives 403 for every mutation route.
- Changing role fields in browser storage or request body never changes permissions.
- A viewer cannot retrieve private attachments or owner-only share management data.

### Integrity and synchronization
- Replaying identical idempotency key/request produces exactly one mutation.
- Reusing an idempotency key with different body returns 409.
- Stale revision returns 409 and preserves current data.
- Pagination/cursor retries do not omit or duplicate logical records.
- False, null, empty and zero values survive round-trip.
- All source collection counts and canonical payload hashes match the approved staging manifest.
- All attachment sizes and SHA-256 checksums match the manifest.

### Resilience and client behavior
- Offline edits remain in a local outbox until confirmed.
- Network interruption and retry do not create duplicate records.
- Conflicts are visible and recoverable; no silent overwrite.
- Test desktop, tablet and mobile, including reload and sign-in persistence.
- Backup restore and rollback are rehearsed before any production decision.

## 7. Explicitly out of scope

This specification does not select an identity provider, provision Cloudflare resources, apply SQL to Cloudflare D1, upload objects to R2, deploy a Worker, change the GitHub Pages frontend, change the public URL, or alter Firebase. Those require separate implementation access and verification. Production cutover requires a separate explicit approval after staging acceptance.
