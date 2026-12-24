# Authoritative library reconciliation probe

Read [REPORT.md](REPORT.md) first. Python standard library only. No app changes, no browser, no uploader, no live account. This is a local research boundary, **not an authenticated network client**.

## Reproduce on disposable data

```sh
export PYTHONDONTWRITEBYTECODE=1
python -m unittest -v
python benchmark.py > my-synthetic-results.json
d=$(mktemp -d)
python fixtures.py "$d/demo"
for n in 1 2 3 3; do
  python local_source.py --grant "$d/demo/fixture-grant.json" --source "$d/demo/fixture-r$n.ndjson" --db "$d/demo.sqlite"
done
```

Expected CLI: +10; regional +1/−0; authoritative +0/−1; then already_committed without source mutation. The adjacent resolver integration test runs with sibling p0-content-resolver-module/resolver.py; otherwise this one test is explicitly skipped. No private input needed for any synthetic test. Historical opt-in probe: archived_partial.py --input <explicit-authorized-file> expects the exact legacy schema and the known 2475-row distribution. It only emits aggregates. No actual IDs/snapshots are included or reconstructed. This is not a generic parser for unknown personal files.

## Interface and trust boundary

- Book.install(scope, permission_ref, deadline, pins) is privileged local configuration, **not** supplied by an incoming API response. The file adapter requires a separate grant translated by the caller. A pin is the SHA-256 of the canonical plan, approved by the source integration for that exact immutable scope and revision; it is not a signature or an auth mechanism. Do not accept both the input file and a self-issued grant from an untrusted provider. The Python caller can write its own database and must be trusted. Use private storage; encryption is not implemented.
- Scope = [source, account, likes|favorites|collection|history, stable_collection_id_or_null]. Plan keys: scope, immutable opaque rev, trusted monotonic seq (never sort opaque server tokens), preceding rev for delta in base, region, filter, mode, expected raw rows including duplicates, rolling chain, lease deadline. Adapt literal provider secrets/continuations to opaque local handles: no bearer credentials should be stored here.
- Each source NDJSON contains one bounded plan line followed by page objects with exactly scope, rev, region, filter, cursor, next and rows. First cursor = empty string, last next = null. Empty nonterminal pages are allowed; unique cursors and page limit still apply. For each page: apply SHA-256 to canonical JSON (UTF-8, recursively sorted keys, compact separators, no ASCII escaping); fold the previous 32-byte value, initially zero, and the page hash into SHA-256. The trusted plan binds the end hash. Credentials never belong in the manifest.
- Rows: {"id":"<ASCII decimal string>","op":"present"|"removed","date":{"field":"...","raw":"..."}}; date optional. Supported tagged fields depend on kind: liked_at, saved_at, added_at, watched_at; removed_at for explicit removals; source_observed_at when action time is not known. Preserve ISO-style source text and timezone if supplied, never manufacture precision. History requires a stable event string in addition to the video ID. A missing stable event key is a rejection, not an invented repeat watch. For collections, edges are keyed on stable collection ID, not names; collection title/order/deletion is out of scope.
- begin → page* → finish is atomic at publication. checkpoint exposes an open run's current opaque position; do not treat it as a completed snapshot. abort(r,reason) records a stop and discards staging; reap_expired() drops expired staging before a new revision after restart. Input shape errors during ingestion cause the CLI to abort; a process crash leaves resumable state. Use a fresh revision/sequence after an abandoned/expired run and acquire a fresh independent proof, if available. A raw live cursor without snapshot guarantees is always partial; this probe expects a bounded snapshot manifest.
- view returns current vs last_known status, as-of revision and source date. A newer failed/open attempt leaves current unknown. Unchanged keys in a delta are conservatively treated as not positively revalidated by that delta. resolver_ids streams only last-known present IDs (or distinct historical IDs) as (id,None), not canonical URLs or other metadata. The history ledger appends source events; the audit ledger records relation transitions. Revocation blocks reads and writes; purge cascades local content. Backend retention, encrypted backup and multi-process UI policy are integration responsibilities.
