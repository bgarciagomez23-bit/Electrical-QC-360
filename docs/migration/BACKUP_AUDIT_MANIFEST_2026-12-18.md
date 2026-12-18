# ELECTRICAL QC 360 — Backup audit manifest

**Audit date:** 2026-12-18  
**Source export:** `ELECTRICAL_QC360_BACKUP_2026-12-18 (1).json`  
**Application:** ELECTRICAL QC 360  
**Export timestamp:** `2026-12-18T18:33:47.001Z`

## Source integrity

- JSON parse: valid.
- File size: 1,286,188 bytes.
- SHA-256: `040d57c9fa25b66f183946039df1da4d2d1e3f342049bbc602775f8db1fbcb17`
- The source backup remains outside this repository. No personal inspection payloads or embedded photos are committed here.

## Inventory

| Store key | Count / size observed |
|---|---:|
| areas | 20 |
| inspections | 1 |
| equipmentSurvey | 5 |
| reminders | 31 |
| projects | 144 |
| customChecklists | 39 |
| dailyReports | 3 |
| measurements | 16 |
| weeklyActivities | 5 |
| lightingForceRows | 3 |
| checklistAreas | 9 keys |
| checkstate | 143 keys |
| boardChecklistSimplifiedV1 | 23 keys |
| checksubstate | 111 keys |
| checklistNotes | 10 keys |
| tests | 0 |
| ncs | 0 |
| materials | 0 |
| releases | 0 |
| assets | 0 |

Additional checks:
- 20 areas have unique IDs.
- 39 custom checklists have IDs and no duplicate IDs.
- 583 checklist criteria were counted across the custom checklist definitions.
- `projects` contains 144 entries without an `id` field. Do not deduplicate or discard them. The importer must assign deterministic migration keys while preserving each original entry and its order/content.
- `lightingForceRows` also lacks IDs; assign deterministic migration keys without changing the source.
- `checkstate`: 133 truthy and 10 falsey values. Preserve both.
- `checksubstate`: 111 truthy values. Preserve all.
- `checklistNotes`: 10 non-empty values. Preserve verbatim.
- Empty arrays (`tests`, `ncs`, `materials`, `releases`, `assets`) are part of the observed source state and must remain represented.
- 11 photo-related arrays/fields were identified, including one embedded base64 data URI of 95,095 characters. Photo references and remote URLs require separate classification before any R2 transfer.

## Migration handling requirements

1. Treat this export as an immutable source snapshot. Never edit it in place.
2. Preserve all records, false values, empty collections, notes, selection state, and checklist progress.
3. For records without IDs, generate stable keys from source collection + original position + canonical content hash; retain the original object unchanged in a raw payload field.
4. Classify each photo value as embedded data, remote URL, or application-local reference. Verify readability and SHA-256 after staging before any migration cutover.
5. Import only into an isolated Cloudflare D1 staging database. Keep Firebase as the active production source until owner-approved validation and rollback checks pass.
6. Record per-collection source/import counts and compare canonical record hashes. Do not use last-write-wins to resolve conflicts.
7. Never commit the source JSON, base64 photo payloads, credentials, or private inspection data to this repository.

## Current status

This manifest documents a read-only audit only. No D1 database has been provisioned, no SQL has been applied, no records or photos have been imported, and Firebase / GitHub Pages / the production frontend have not been modified.
