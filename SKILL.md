---
name: harness-brand
description: Use when a deck, blog, infographic or document must follow a named company brand. Starts branded decks, fills white paper and solution brief templates, rebrands existing Google Slides or Docs, audits PowerPoint decks and builds brand packs.
---

# Harness Brand

Harness Brand reads user-supplied **brand packs** from a configured local folder: `brands/<id>/pack/` for each brand, `brands/icon-libraries/` for the icon
libraries they share. It never changes a brand it reads; only the `pack` commands write, and
only into the pack or library folder they are given.

Run every command from this skill's folder:

```sh
node scripts/harness-brand.mjs <command> [options]
```

If `node` is not on PATH and the Harness Slides bundle is installed, run the same command with
`"$HOME/Library/Application Support/Harness Slides Bundle/bin/node"` in place of `node`.

Use the commands and paths it prints as given, never the folder behind a link. `brands` lists brands and variants, and
`doctor` says what is missing. With no brands folder set, ask for it and run
`data --set FOLDER`.

Honor an explicitly chosen brand. Otherwise retain a settled project choice or ask
once before drafting. Do not infer identity from product names in the content.
Load only the selected brand's guidance and the references needed for this task.

## Slides

Start with `guidance start --skill slides --project DIR --brand BRAND` and keep its `task`;
a later session runs `guidance resume --task ID` with the same options. Read its `entry`,
[references/harness-slides.md](references/harness-slides.md), before building: it holds the
steps and checkpoints. `brand.commands` gives every other command the deck needs. To audit a
finished deck, follow [references/slide-review.md](references/slide-review.md).

## Blogs and infographics

`contract export --medium blog --brand BRAND --output NEW_DIR [--voice-profile FILE]` gives
the writer the brand's colours, type, rules and voice and naming, with the author's voice
kept apart.

## Making or changing a brand pack

A pack is made from the brand's own files with the `pack` commands and finished by a person
or an assistant: see [docs/brand-pack-format.md](docs/brand-pack-format.md) and
[references/building-a-pack.md](references/building-a-pack.md). Icon libraries are described
in [docs/icon-library-format.md](docs/icon-library-format.md).

## An existing deck or document

To restyle a Google Slides deck or Doc in place, read
[the rebranding workflow](references/rebranding.md). To put a document into a brand's white
paper or solution brief template, read only
[document templates](references/document-templates.md): the source can be a Google Doc, a
`.docx` or a `.md`. A local PowerPoint deck must be imported to Google Slides first. Keep
business content and return a new copy. Never substitute generation or another brand for an
unsupported profile. Brand-specific shortcuts call the same shared worker.
