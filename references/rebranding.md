# Rebrand an existing Google file

Use this mode to preserve business content while replacing template identity. New
narrative content and major redesign belong to Harness Slides or another authoring
workflow. The engine uses gcloud and Drive export/import and returns a separate
native Google Slides or Docs copy. It never edits the source or changes sharing.

## Select and inspect

Choose a brand explicitly. Run `node scripts/harness-brand.mjs rebrand status --brand ID`
to locate its installed rulebook, brand-specific workflow and template guidance.
Read those selected references, then inspect every source slide/page. Preserve
wording, names, notes, links, QR codes, data, meaningful grouping and content images.
A first slide is not automatically a cover. Inspect old logos and functional symbols
before requesting their removal or replacement. Image-only slides are refused.

Profiles may require a private `--template-plan FILE` identifying inspected shape
roles. Follow that profile's alignment mode; do not infer roles from font size alone.
Keep exact planned type sizes. Report fitting conflicts instead of shortening copy,
splitting slides or silently shrinking planned typography.

## Run

From the Harness Brand folder:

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

Options include `--account`, `--folder`, `--name`, `--template-plan`, `--icon-map`,
`--remove-brand-shape`, and `--run-dir`; `rebrand run --help` describes them.
Default output name is `<original>-branded`. Icon search and inspected replacement
use `rebrand icons --brand ID ...`; read the selected profile's icon reference.

## What the worker keeps and reports

The worker refuses a deck rather than deliver text hidden behind a shape. A title or
subtitle too long for the brand size keeps the brand's position at a smaller standard
size and one line, reported as `title_size` or `subtitle_size`; when a quarter or more
of the subtitles are too long, the whole deck uses the smaller size. White text keeps a
fill that carries it, code keeps a code font unless the brand's profile says otherwise, and a link that
is a button's whole label moves to the button, because Google recolours links in text.
Old-brand artwork inside a content picture is left for the author: name it in the report.

## Review and report

In every page pair, check the corners and header row first: badge numbers and labels,
buttons, subtitle wrapping, title alignment across slides, and the closing slide.

Read `report.md` and `result.json` in the reported private run folder. Compare
source and branded renders, verify business content, and inspect the returned
native Google file or its PDF export. Return the native URL, report link,
slide-by-slide changes and unresolved findings. `branded_with_exceptions` is a
qualified result, not full compliance. An output without completed visual review
must be described as awaiting visual acceptance.

If a copy was created before verification failed, retain its URL and diagnose that
copy. Do not blindly rerun creation. `--verify-copy URL` rechecks content read-only;
it does not replace visual review. Google conversion may alter unsupported native
features, wrapping and pagination; no lossless-fidelity promise is made.

## Setup and updates

The installer sets up the private Python 3.11+ runtime when selected data contains
rebranding profiles. To install or deliberately refresh profiles:

```sh
node scripts/harness-brand.mjs rebrand setup --data /path/to/brands
```

This verifies sealed files and records a local snapshot for each supported brand.
Runtime checks those snapshots and never fetches or silently updates brand data.
A profile may provide a small named skill shortcut; all shortcuts use this same
worker and Python environment, and are linked through Harness Brand's installed
address (`…/Harness Brand/current/brand-skills/<name>`), so an update leaves the
links as they are.

The Python environment, the snapshots and the shortcuts belong to the installed copy
of Harness Brand. Installing an update sets them up again; when it did not, `rebrand
run` and `rebrand status` refuse and name the command above in full. Nothing a run
saved is tied to the version that made it: reports record the worker version and
asset identity for information only. A run given no `--run-dir` keeps its report and
files in `rebrand-runs/` beside the installed copy, where an update leaves them.
`rebrand status` gives the rulebook and references through the installed address.

Use the existing intended Google login. If Drive authorization is missing:
`gcloud auth login --enable-gdrive-access --force`. No Cloud project or gws is needed.
Local preview requires LibreOffice and Poppler; do not install system applications
without authorization. Rebranding does not require Harness Slides.

## A document in a brand template

To put a document into the brand's white paper, solution brief or other document
template (not just restyle it), read [document templates](document-templates.md) first:
`python3 scripts/brand.py 'GOOGLE_DOC_URL_OR_FILE.docx' --document ID --output both`.
