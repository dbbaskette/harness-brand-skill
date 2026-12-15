# Rebrand an existing Google file

Use this mode to preserve business content while replacing template identity. New
narrative content and major redesign belong to Harness Slides. To put a document into a
white paper or brief template read only [document templates](document-templates.md). The
engine exports a Google Slides deck or Doc, restyles it and imports a separate native copy.
It never edits the source or changes sharing. A local file must be in Google Drive first.

## Select and inspect

Choose a brand explicitly. `node scripts/harness-brand.mjs rebrand status --brand ID` gives
its rulebook (`rules`) and its `references` folder. Read the workflow in that folder, and the
template alignment guidance when it has any. Open the rulebook only when a reported exception
needs explaining. Then inspect every source slide or page. Preserve wording, names, notes,
links, QR codes, data, meaningful grouping and content images. A first slide is not
automatically a cover. Inspect old logos and functional symbols before requesting their
removal or replacement. Image-only slides are refused.

Profiles may require a private `--template-plan FILE` identifying inspected shape
roles. Follow that profile's alignment mode; do not infer roles from font size alone.
Keep exact planned type sizes. Report fitting conflicts instead of shortening copy,
splitting slides or silently shrinking planned typography.

## Run

From the Harness Brand folder (a brand shortcut's `SKILL.md` has its own command, which
already fixes the brand):

```sh
node scripts/harness-brand.mjs rebrand run 'SOURCE_URL' --brand ID --review
```

`--review` uses the calling harness's existing login: Codex/OpenAI or Claude
Code/Anthropic. Obtain missing authorization to send these pages and extracted text
to that provider; existing authorization persists. An undetected terminal must name
`--reviewer codex|claude`. Review is read-only, with at most two model calls and one
bounded repair batch. It does not change harness settings or rewrite content.

Use `--dry-run --preview /tmp/deck.pptx` (or `.docx`) for local preview only. Do not
routinely repeat preview and creation. Without model review, render and visually
inspect every page yourself, including Google's native export. Content hashes,
font counts and palette checks do not establish visual acceptance.

`rebrand run --help` describes the other options. Default output name is
`<original>-branded`. Icon search and inspected replacement use
`rebrand icons --brand ID ...`; read the profile's icon reference.

## What the worker keeps

The worker refuses a deck rather than deliver text hidden behind a shape. A title or
subtitle too long for the brand size keeps its position at a smaller standard size,
reported as `title_size` or `subtitle_size`; when a quarter or more of the subtitles are
too long, the whole deck uses the smaller size. White text keeps a fill that carries it,
code keeps a code font unless the profile says otherwise, and a link that is a button's
whole label moves to the button, because Google recolours links in text. Old-brand artwork
inside a content picture is left for the author: name it in the report.

A picture, footer, date or bar is removed only when it repeats across slides or comes from
the old template; one that is unique to a slide stays. A slide's background picture stays
behind its content, and a deck is refused when no text colour can be read on it. A table
gets the brand's header only where the source has one, and cells whose colour means
something (a status) keep it. A slide with no safe heading gets no title, and the report
says so. A `removed` count in the result means content may be gone: read "What was removed" in `report.md` and repeat to the person anything there
that could be content.

## Review and report

The run prints a short result. Read the `report.md` it names. Open `result.json` beside it
only to look up something the report leaves out. In every page pair, check the corners and
header row first: badge numbers and labels, buttons, subtitle wrapping, title alignment
across slides, and the closing slide. Verify business content, and inspect the returned
native Google file or its PDF export.

Return the native URL, report link, slide-by-slide changes and unresolved findings.
`branded_with_exceptions` is a qualified result, not full compliance. An output without
completed visual review must be described as awaiting visual acceptance.

If a copy was created before verification failed, retain its URL and diagnose that
copy. Do not blindly rerun creation. `--verify-copy URL` rechecks content read-only;
it does not replace visual review. Google conversion may alter unsupported native
features, wrapping and pagination; no lossless-fidelity promise is made.

## Setup and updates

When `rebrand run` or `rebrand status` says rebranding is not set up, run the command it
names. To adopt changed brand profiles:

```sh
node scripts/harness-brand.mjs rebrand setup --data /path/to/brands
```

This verifies sealed files and records a local snapshot for each supported brand. A run
checks that snapshot and never fetches or silently updates brand data. A run given no
`--run-dir` keeps its report in `rebrand-runs/` beside the installed copy, where an update
leaves it.

Use the existing intended Google login. If Drive authorization is missing:
`gcloud auth login --enable-gdrive-access --force`. No Cloud project or gws is needed.
Local preview requires LibreOffice and Poppler; do not install system applications
without authorization. Rebranding does not require Harness Slides.
