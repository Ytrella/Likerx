# Exact-ID metadata resolver — isolated P0 reference module

Python 3.12 standard library, no network adapter, cookies, credentials, ML, media playback or download. A caller supplies an **exact digit string**, not a likes page, and a set of explicitly approved local snapshots. Existing evidence is returned per field. A local lookup is never proof that a post is public, playable, or currently exists.

## Reproduce the synthetic engineering test

```sh
python -B -m unittest -v
python -B bench_scale.py
```

Sizes 10, 100, 1000. Constructed 26-character numeral strings, artificial source contents, generated in a temporary directory; never sent to a service. The code verifies unique lookup counts, checkpoint/resume, populated fields, and warm reuse. Times vary with the computer/storage.

## Plug in an explicitly authorized local source

The operator must verify permission and license independently; manifest text **does not grant permission**. Never enter credentials into the manifest. Inputs should be mode 0600 in a private directory. One immutable JSONL snapshot. Each line contains `id` (1–32 ASCII digits including leading zeroes; never numeric) and approved nullable string fields only: `canonical_url, caption, author, title, published_at, thumbnail_ref, media_ref, editorial_context`. Supply `published_at` only from an explicit publication timestamp, never the archive's date-liked field. Do not map an editorial description/title to an original creator caption/title. For third-party article context use **editorial_context** only. Nothing implies ownership, public-domain status, current availability or redistribution rights. Asset refs are opaque local tokens, no paths or HTTP assets; this module never verifies or opens the underlying file. A source with projected/private fields must be minimized **before** import, not logged and discarded.

Request file: separate JSONL containing `{"id":"00001"}` (synthetic example); may also have a matching `canonical_url`. Direct canonical URL must explicitly contain the identical ID; no short-link resolution, handle inference, redirects, queries or tokens. Owner-provided links and source-proven fields are counted separately. Unknown fields remain null. A duplicate input schedules no double lookup. Conflicting snapshot rows make the entire source+ID ambiguous; no arbitrary row winner. Across separately approved fresh sources, individual values prefer lower declared priority, then source name; receipts for the other source remain attached. No blending into a new text.

Manifest JSON example (illustration only, deliberately expired):
```json
{"source":"local_owner_export","permission":"REFERENCE_TO_VERIFIED_OWNER_GRANT","license":"owner-authorized-private-metadata-only","scope":"private_local_metadata","allowed":["caption","canonical_url"],"ttl":3600,"miss_ttl":300,"interval":0,"not_after":1,"priority":0}
```
Set the exclusive UTC Unix deadline to the actual approved local usage window, not an invented entitlement. Policy changes cannot silently re-enable a stopped source.

```sh
python -B run_local.py --source /private/source.jsonl --requests /private/queries.jsonl --policy /private/policy.json
```

Default: private temporary SQLite deleted at exit and **aggregates only** on stdout. With `--private-db /private/state/cache.sqlite`, the parent directory must be owner-only and SQLite stays private for resume. This is a **plaintext** research store, use only in a trusted private location; no cloud backups or telemetry. For a paced local source the CLI returns RATE_WAIT instead of sleeping/retrying; the caller may run again after `next_at` with the **same private DB** so the limit survives. The CLI rejects an ephemeral DB for a nonzero interval. An ephemeral DB is suitable only for one-shot zero-interval local experiments, never to avoid a gate. A persistent approved controller/database is required for any persistent quota. Do not manually delete, change source identity, or rotate DBs to clear a stop.

Use Python `Resolver.bind(Policy, adapter)` for additional trusted, pre-authorized **local** sources; the adapter must identify its immutable snapshot by SHA-256 and return an `Observation(item,status,fields,locator)`. Keep the source file corresponding to the digest under the applicable permission to re-check a receipt. Never publish snapshots or per-row results without appropriate permission. `resolver.view(id, now)` is the private service API, **not** the public CLI. It returns nullable fields, source+revision+row+policy+checked/expires provenance per accepted field, other receipts, and stale count. The owner input link has only reference provenance. An unknown source miss is not a deleted/private post determination. Local cache TTL is time since local lookup, not upstream post freshness.

The host must verify the publisher/dataset rights and scope before loading any snapshot, protect the database, supply a trusted nondecreasing UTC clock, schedule expiry/revocation/cleanup, and bind only the approved field list. `revoke(source)` purges its cached values immediately and persists a closed gate; `prune_expired(now)` purges expired receipts. Expired data are excluded from reads even before scheduled pruning. SQLite secure_delete is not a guarantee against host backups, already exported data or open-file copies. A changed same-policy snapshot requires explicit `replace_local_snapshot` which invalidates old fields/jobs and preserves the existing rate/stop gate. Original input references are distinct from source-derived values and are retained until the private database is destroyed.

Queue state is committed per item. Before the call: pending → claimed plus durable rate gate, one inflight lookup/source. Success or local miss/conflict → one atomic receipt plus done. Clean restart resumes pending; after an interrupted ambiguous call, explicitly call `recover_interrupted()` **only after ensuring no worker is active**: source quarantined, no replay. 401/403/429/CAPTCHA/DRM, unclassified source errors and invalid provenance close the whole source gate, even after rebind. Previously validated receipts (except revoked/expired) remain usable until TTL. No network fallback or attempt to route around a denial. 'missing' is a negative lookup in this exact local snapshot; do not implement it by treating an access denial as a miss.
