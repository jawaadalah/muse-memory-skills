# Claim Schema Reference

One JSON object per memory note. Input to a batch render is either a
single object, an array of objects, or one object per line (JSONL) — the
renderer must state which it accepts and reject the rest.

## Fields

| Field | Type | Required | Rule |
|---|---|---|---|
| `title` | string | yes | Non-empty; unique across the batch and the vault |
| `source` | string | yes | Non-empty; specific enough to re-open |
| `source_type` | string | yes | One of: `user_statement`, `document`, `web`, `chat`, `tool_output`, `observation` |
| `verified_at` | string | yes | `YYYY-MM-DD`; a real date; not in the future |
| `confidence` | string | yes | `high`, `medium`, or `low` |
| `status` | string | yes | `active`, `superseded`, `disputed`, or `stale` |
| `superseded_by` | string | when superseded | Title of the replacing note |
| `tags` | array of strings | no | Lowercase, hyphens allowed |
| `aliases` | array of strings | no | Alternative names for link suggestions |
| `body` | string | yes | The claim content, Markdown; quotes inside it must be real quotes from the source |

## Validation order

1. JSON parses.
2. Required fields present and non-empty.
3. Enum fields hold allowed values.
4. `verified_at` parses as a date and is not in the future.
5. Conditional fields: `superseded` ⇒ `superseded_by` present.
6. Titles unique within the batch; output filenames unique and safe.

Any failure rejects the batch (or, in per-record mode, that record with
its reason recorded). Validation never edits the data to make it pass.

## Safe filename rule

`safe_name(title)`: keep letters, digits, spaces, and hyphens; collapse
runs of whitespace to one space; strip leading/trailing spaces and dots;
replace path separators and `<>:"/\|?*` with a hyphen; cap at 100
characters. The result must be non-empty and must not end in a dot.
