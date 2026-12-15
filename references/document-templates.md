# A document in a brand template

When the person wants a document put into the brand's white paper, solution brief or
other document template (not just restyled), use the template mode. `documents --brand ID`
lists the templates: read each one's `notes` (fonts, placeholders, whether it is official).
When the person has not said which, ask, do not guess between a brief and a paper.

From the Harness Brand folder:

```sh
node scripts/harness-brand.mjs rebrand run SOURCE --brand ID --document white-paper-tech --output both
```

From a brand shortcut's folder, use the `scripts/brand.py` command in its `SKILL.md`
instead. It takes the same options without `--brand`. `SOURCE` is a Google Doc URL or a local
`.docx` or `.md`. A Word file from a local source needs no Google login. For anything else
use the existing login, or `gcloud auth login --enable-gdrive-access --force`.

`--output` is `word`, `google` or `both` (the default): produce the one(s) asked for. The
source is read, never edited. The result is named
`<source>-<brand>-branded`. The template keeps its cover, running head, footers, back
page and styles; the source's words replace the sample copy. Bold, italic, underline,
strike and super/subscript are kept, code keeps a fixed-width face, and every other source
format is dropped. Lists keep their levels and numbers, right-to-left text its direction,
and endnotes are set as footnotes. The run refuses to write anything if text, a link, a
picture, an equation or a note would be lost, and checks the Google copy again after import.
It also refuses a source with unresolved tracked changes: resolve them in a separate copy first.
If Google fails after the Word file is written, the run ends `incomplete` and names that file.

## Sidebars, an icon row and page breaks

A template's main column takes the source's words. Its other slots take a layout file,
given with `--layout layout.json` and `--output word` or `both`:

```json
{"closing_from": "Why us",
 "page_break_before": ["The platform"],
 "figure": {},
 "icon_row": {"before": "The risks", "items": [{"icon": "functional-icons.database", "label": "AI-ready data", "detail": "Governed data products"}]},
 "sidebars": [{"page_of": null, "blocks": [{"type": "heading", "text": "At a glance"}, {"type": "bullet", "text": "**Reach** – where it runs"}]},
              {"page_of": "The platform", "blocks": [{"type": "stat", "text": "76 percent …", "attribution": "A survey, 2026"}]}]}
```

Each heading named must match exactly one level-1 or level-2 heading of the source; otherwise
nothing is written. `page_of: null` is the opening page. Block types are `heading`, `body`,
`bullet`, `stat` and `quote`; a `stat` or `quote` needs its `attribution`, and a `quote` is only
for words a source attributes to a named person. `**bold**` is the only inline markup. An icon
row takes one to four icons from the brand's library (`rebrand icons --brand B search …`).
`closing_from` names the section that opens the final page; without it the last level-1 section
does. `figure: {}` keeps a picture on one page with the paragraph after it.

In a `.md` source, `# ` is the title, a whole line in _italics_ under it the subtitle, `## ` and
`### ` level-1 and level-2 headings, with `- ` bullets, `1. ` numbered items (indent for a deeper
level; each list starts at its own first number), `**bold**`, `*italic*` and `![alt](file)` pictures
read from beside the file.

With LibreOffice and poppler present the result is rendered, and the report's "Layout" part
gives the page count, the pages the sidebars are on and whether the subtitle fits one line.
A warning names any page where two sidebars overlap. Tell the person those findings. Word may
break pages a line or two differently. Without those tools the layout is reported as unchecked.

## Report

The run prints a short result. Read the "Document template" section of the `report.md` it
names and tell the person:

- the title and subtitle used, and whether they were guessed (a source with no Title
  style gives its first heading as the title and a short line under it as the subtitle);
- anything listed as not carried: the source's own header and footer, text boxes, comments,
  charts and the grid of a table inside a table are named there;
- that the Word file is the faithful output: its table of contents fills in page numbers
  when Word updates the field, and the Google copy can lose page furniture (a footer
  logo) and keeps a contents list without page numbers;
- any warning that the template is not an official one for the brand.

Look at the rendered pages before calling it done: a long subtitle can run into cover
artwork, and wide pictures are scaled to the text column. `--review`, `--template-plan`,
`--verify-copy` and `--dry-run` do not apply to this mode.
