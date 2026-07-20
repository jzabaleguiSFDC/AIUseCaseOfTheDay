# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Tooling to turn AI use-case submissions from the team into an **HTML slide deck — one slide per use case**.

The team fills a Slack/Google form titled *"AI Use Case of the day"*. Responses land in a Google Sheet:
- URL: https://docs.google.com/spreadsheets/d/1napruiNTaaG5CfzTcImqBuYPaB3EUzSi4OLlDk6qA_4/edit?gid=1453277372
- Spreadsheet ID: `1napruiNTaaG5CfzTcImqBuYPaB3EUzSi4OLlDk6qA_4`
- gid: `1453277372`

Pipeline: **Sheet → normalize rows → render HTML deck.**

> Status: greenfield. Repo is empty. The sections below describe the intended architecture, not existing code.

## Data model (Sheet columns = form questions)

Form response sheets prepend a `Timestamp` column, then one column per question, header = full question text. Expect these fields (order as in the form):

| Field | Type | Required | Notes |
|---|---|---|---|
| Name of the Use Case (english) | short | yes | slide title |
| Describe the Use Case that you solved with AI | paragraph | yes | slide body |
| In which stage of a project did you apply AI? | dropdown | yes | enum / tag |
| Which AI tool did you use? | multiple choice | yes | tag; may be "Other" |
| In case you have selected Other which one? | short | optional | fallback when tool = Other |
| What raw info did you use to feed the AI? | short | yes | inputs |
| Did you use automatic integration to other systems such as APIs or MCPs?? | short | optional | note the double `?` in the header |
| How much time in hours do you think this AI use saved you? | short | yes | numeric-ish, may be free text |
| What steps would you have had to take without AI? | paragraph | yes | "before" narrative |
| Are you able to share simple steps so anybody can do the same? | rich text | optional | may contain HTML/markdown |
| Can you provide a link with public access to share the result? | short | optional | render as link only if non-empty |

Data hygiene rules that matter for rendering:
- **Match columns by header substring, not by index** — question order or added columns will shift positions and break positional access.
- **"Which AI tool"**: when value is `Other`, use the *"In case you have selected Other"* column as the real tool name.
- **Optional fields are often blank** — guard every optional field; only emit link/steps/integration blocks when present.
- **Time-saved is free text** ("~2", "3 hours", "half a day") — don't assume it parses to a number.
- **Rich-text / URL fields are user-authored** — escape or sanitize before injecting into HTML.

## Accessing the Sheet

The Sheet is **private (requires Google auth)** — a plain `curl .../export?format=csv` returns a Google login page, not data. Options:
- Preferred: read via a Google Workspace / Sheets MCP tool (load that MCP server before the session; it is not loaded by default here).
- Fallback: user does File → Share → publish-to-web (or downloads CSV) and drops the CSV in the repo.

Do not hardcode credentials. Treat the exported CSV as the input contract regardless of source.

## Deliverable: the deck

- Single self-contained `.html` file (inline CSS/JS, no external build) so it opens anywhere and is easy to share.
- One `<section>`/slide per use case; keyboard nav between slides.
- Slide layout driven by the fields above (title, description, stage + tool tags, inputs, time saved, before-AI steps, optional how-to, optional result link).

## Conventions

- English is the content language (the form's "(english)" field name is intentional); UI labels in English.
- Keep the generator and the template separable: a data step (Sheet/CSV → normalized JSON array of use cases) and a render step (JSON → HTML). This lets the deck regenerate whenever new form rows arrive without re-parsing logic changing.
