# AI Use Case of the Day

Tooling that turns AI use-case submissions from the team into a self-contained **HTML slide deck** — one slide per use case.

**Live deck:** https://jzabaleguisfdc.github.io/AIUseCaseOfTheDay/

## What it does

The team fills a Slack/Google form (*"AI Use Case of the day"*); responses land in a private Google Sheet. This repo turns those rows into a shareable deck.

**Pipeline:** `Sheet → normalize rows → render HTML deck`

## Files

| File | Purpose |
|---|---|
| `usecases.json` | Normalized use-case data (source of truth for the deck) |
| `generate_deck.py` | Renders `usecases.json` → `deck.html` |
| `merge_usecases.py` | Merges new/changed Sheet rows into `usecases.json` (adds new, updates changed, preserves manual edits) |
| `deck.html` | Rendered, self-contained deck (inline CSS/JS, no build step) |
| `index.html` | Redirect to `deck.html` for GitHub Pages |
| `.claude/skills/update-usecases/` | Claude Code skill to sync the deck from the Sheet |

## Regenerate the deck

```bash
python3 generate_deck.py        # usecases.json → deck.html
```

## Update from the Sheet

The Sheet is private (requires Google auth). Pull new rows via a Google Workspace / Sheets MCP tool, then:

```bash
python3 merge_usecases.py       # merge Sheet rows into usecases.json
python3 generate_deck.py        # re-render deck.html
```

Or, in Claude Code, run the `update-usecases` skill: *"check the sheet"* / *"actualiza el deck"*.

## Deck

- Single self-contained `.html` — opens anywhere, easy to share.
- One `<section>`/slide per use case; keyboard nav between slides.
- Slide fields: title, description, project stage + AI tool tags, inputs, time saved, before-AI steps, optional how-to steps, optional result link.

## Conventions

- Content language is English.
- Data step (Sheet/CSV → normalized JSON) and render step (JSON → HTML) are kept separate, so the deck regenerates when new rows arrive without changing parse logic.
- Match Sheet columns by **header substring**, not index (question order may shift).
