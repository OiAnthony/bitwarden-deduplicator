# bitwarden-deduplicator

Offline CLI to deduplicate a Bitwarden JSON export. The tool never touches your
online vault — it reads the export file, writes a deduplicated copy, and emits
an audit report so every merge decision is traceable.

## Install

```bash
uv sync
# or, globally:
uv tool install .
```

## Usage

```bash
bitwarden-dedup vault.json                       # writes vault.dedup.json + vault.dedup.report.json
bitwarden-dedup vault.json -o cleaned.json       # custom output; report defaults to cleaned.report.json
bitwarden-dedup vault.json -o cleaned.json --report audit.json
```

Exit codes: `0` success, `1` IO/parse error, `2` input structure is not a
Bitwarden export.

## Safety

- **Always keep the original export.** The tool does not modify the input, but
  a human-reviewable backup is your insurance before re-importing anywhere.
- **Nothing is uploaded.** Domain normalization uses `tldextract` in offline
  mode against its bundled Public Suffix List snapshot.
- **Password conflicts are never silently resolved.** Items with the same
  `(domain, username)` but different passwords are both kept and listed in the
  `conflicts` section of the report.

## Grouping logic

Login items (`type == 1`) with a non-empty first URI and non-empty username
are grouped by `(registrable_domain(first_uri), username, password)`.

- Only the **first** URI participates in grouping — cross-domain items (e.g.
  `[github.com, gitlab.com]`) do not bridge unrelated accounts. All URIs are
  still preserved in the merged output.
- Non-login items, as well as logins missing URIs or username, are passed
  through unchanged.

Merge rules (per field):

| Field          | Rule                                                 |
| -------------- | ---------------------------------------------------- |
| `name`         | shortest non-empty (first appearance breaks ties)    |
| `login.uris`   | union, deduped by exact `uri` string, first-seen order |
| `notes`        | first non-empty                                      |
| `folderId`     | first non-empty                                      |
| `login.totp`   | first non-empty                                      |
| `favorite`     | logical OR                                           |
| `fields`       | union, deduped by `name`                             |
| `revisionDate` | max (latest)                                         |
| `id`           | inherited from the group's latest-revision primary   |

## Audit report schema

```json
{
  "merged": [
    {
      "kept_id": "uuid-of-primary",
      "removed_ids": ["uuid", "uuid"],
      "group_key": {
        "domain": "google.com",
        "username": "alice@x.com",
        "password_sha256_prefix": "abcdef012345"
      }
    }
  ],
  "conflicts": [
    {
      "group_key": {"domain": "github.com", "username": "bob"},
      "item_ids": ["uuid-1", "uuid-2"],
      "reason": "password mismatch"
    }
  ],
  "passthrough_count": 2,
  "stats": {
    "input": 10,
    "output": 7,
    "merged_groups": 1
  }
}
```

Invariants:

- `stats.output` equals the number of items in the dedup JSON.
- `stats.input - stats.output` equals the total number of items listed in
  `merged[*].removed_ids`.
- Re-running the tool on its own output is a no-op: `merged` is empty and
  `stats.input == stats.output`.

## Development

```bash
uv sync
uv run pytest
```
