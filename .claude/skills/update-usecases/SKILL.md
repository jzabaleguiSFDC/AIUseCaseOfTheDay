---
name: update-usecases
description: Check the "AI Use Case of the day" Google Sheet for new or changed submissions and update the deck. Use when the user says "check the sheet", "update the deck", "refresh use cases", "hay casos nuevos", "actualiza el deck", "comprueba el Google Sheet", or asks to sync the deck with the form responses. Fetches rows via the google-workspace MCP, merges into usecases.json (adds new, updates changed, preserves manual edits), and regenerates deck.html.
---

# Update AI Use Cases from the Google Sheet

Keep `deck.html` in sync with the "AI Use Case of the day" form responses. This
skill fetches the sheet, merges changes into `usecases.json`, and regenerates
the deck — **without** clobbering manual polish on rows that did not change.

## Pipeline

```
Google Sheet ──(google-workspace MCP)──▶ .incoming_usecases.json
.incoming_usecases.json ──(merge_usecases.py)──▶ usecases.json  (merged, backed up)
usecases.json ──(generate_deck.py)──▶ deck.html
```

## Constants

- Spreadsheet ID: `1napruiNTaaG5CfzTcImqBuYPaB3EUzSi4OLlDk6qA_4`
- Sheet / tab name: `Form Responses`
- Range to read: `Form Responses!A1:Z1006` (row 1 = headers)
- Working dir: this project root (where `generate_deck.py` lives)

## Steps

### 1. Fetch the sheet

Read the values via the google-workspace MCP tool
`mcp__plugin_google-workspace_vmcp-google-workspace__read_sheet_values` with:
- `spreadsheet_id` = the ID above
- `range_name` = `Form Responses!A1:Z1006`
- `include_hyperlinks` = `true` (the result link cell often carries the real URL as a hyperlink)

If the MCP call fails with an auth/401 error, tell the user to run
`/salesforce-trust-foundations:mcp-auth` (or reconnect google-workspace) and stop —
do not fabricate data.

**Match columns by header text, not position** (order can shift; a column may be
added). Expect these headers (substring match is fine):

| Sheet header (substring) | JSON field |
|---|---|
| `Name of the Use Case` | `title` |
| `Describe the Use Case` | `description` |
| `stage of a project` | `stage` |
| `Which AI tool` | `tools` (see note) |
| `selected Other` | fold into `tools` when the tool value is/contains "Other" |
| `raw info` | `inputs` |
| `automatic integration` | `integration` |
| `time in hours` | `timeSaved` |
| `simple steps` | `steps` |
| `link with public access` | `link` |
| `Submitted By` | `submittedBy` |
| `Timestamp` | `timestamp` |

Notes / hygiene rules:
- **tools**: split the multi-choice cell on commas into a list. If it contains
  `Other`, append the value(s) from the "selected Other" column and drop the bare
  literal `"Other"`.
- **link**: use the hyperlink target if present; only keep values starting with
  `http`. Leave `""` otherwise ("I'll do", "Yes, check readme…" etc. are not links —
  put such prose in `steps`, not `link`).
- Optional fields blank → empty string `""` (empty list for `tools`).
- Do **not** invent a "steps without AI" field — the live form has no such column.
- Keep content English; light copy-editing of obvious typos is fine (matches how
  the existing records were cleaned).

### 2. Write the incoming file

Write a JSON **array** to `.incoming_usecases.json` (one object per data row,
skipping the header row). Each object has all the fields above **plus** a `raw`
array = the original untouched cell values for that row, in sheet order. The `raw`
array is what the merge uses to detect real changes; it is stripped before saving.

```json
[
  {
    "title": "...", "description": "...", "stage": "...", "tools": ["..."],
    "inputs": "...", "integration": "...", "timeSaved": "...", "steps": "...",
    "link": "...", "submittedBy": "...", "timestamp": "...",
    "raw": ["<cell A>", "<cell B>", "..."]
  }
]
```

### 3. Merge

```bash
python3 merge_usecases.py            # merges .incoming → usecases.json (auto-backup)
python3 merge_usecases.py --dry-run  # preview counts only, writes nothing
```

Merge behavior (keyed on `timestamp` + `submittedBy`, changes detected via a hash
of the raw cells):
- new submission → **added**
- existing row whose sheet cells changed → **updated**
- existing row unchanged → **unchanged** (kept exactly, manual edits preserved)
- record with no hash yet (first run) → **migrated** (content kept, hash attached)
- record in the deck but no longer in the sheet → **orphan** (kept, reported — never
  auto-deleted; ask the user before removing)

### 4. Regenerate the deck

```bash
python3 generate_deck.py             # usecases.json + logo → deck.html
```

### 5. Report

Tell the user the merge summary (added / updated / unchanged / orphan counts and
titles) and that `deck.html` was regenerated. Offer to open it (`open deck.html`).
If there were orphans, ask whether to keep or remove them.

## Cleanup

`.incoming_usecases.json` is a scratch file — safe to delete after a successful run.
Timestamped `usecases.*.bak.json` backups are kept; prune old ones if they pile up.
