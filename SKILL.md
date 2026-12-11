---
name: harness-brand
description: Brand packs for branded slides, blogs, infographics and documents: brand guidance, templates and icons. Build and check packs, export brand contracts, audit PowerPoint decks, and rebrand Google Slides or Docs with a local brand profile.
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

The commands and paths Harness Brand prints (in `guidance`, in an exported contract, in
`doctor`) name its installed address, `…/Harness Brand/current`, which stays the same
across updates and always runs the installed code. Use them as given: do not resolve that
path or this skill's link to the folder behind it, which the next update removes. Nothing
saved in a project is tied to the version that wrote it.

The brand commands find the brands folder from `--data FOLDER`, else `HARNESS_BRAND_DATA`,
else the folder recorded with `node scripts/harness-brand.mjs data --set FOLDER`, else the
local brands folder that `data --install FOLDER` copies brands into
(`~/Library/Application Support/Harness Brand/brands` on a Mac).
`brands` lists the usable brands and variants; `doctor` says what is missing.
`documents --brand B` lists a brand's Word document templates (a solution brief, a white
paper) with what each is for and its file; read each entry's `notes` first (fonts it needs,
what is placeholder, whether it is official). To flow a document into one, read
[document templates](references/document-templates.md).
No company or private repository is required. If the folder is missing, ask for the
parent folder containing the user's brand packs; see [setup](README.md#your-brands-folder).
Honor an explicitly chosen brand. Otherwise retain a settled project choice or ask
once before drafting. Do not infer identity from product names in the content.
Load only the selected brand's guidance and the references needed for this task.

## Slides

Read [references/harness-slides.md](references/harness-slides.md) before building a deck: it
holds the steps and checkpoints. Start with `guidance start --skill slides --project DIR
--brand BRAND` and keep its `task`; a later session runs `guidance resume --task ID`. Its
`commands` block gives every other command the deck needs in full. To audit a finished
deck, run `presentation --brand BRAND --file deck.pptx`, then follow
[references/slide-review.md](references/slide-review.md).

## Blogs and infographics

`contract export --medium blog --brand BRAND --output NEW_DIR [--voice-profile FILE]` gives
the writer the brand's colours, type, rules and voice and naming, with the author's voice
kept apart.

## Making or changing a brand pack

A pack is made from the brand's own files with the `pack` commands and finished by a person
or an assistant: see [docs/brand-pack-format.md](docs/brand-pack-format.md) and
[references/building-a-pack.md](references/building-a-pack.md). Icon libraries are described
in [docs/icon-library-format.md](docs/icon-library-format.md).

## Rebranding an existing Google file

For content-preserving branding of an existing deck or document, read
[the rebranding workflow](references/rebranding.md); to put a document into a brand's
white paper or solution brief instead, read
[document templates](references/document-templates.md). Use `rebrand status --brand ID` to
locate only that brand's installed rules and template guidance, then
`rebrand run SOURCE --brand ID`. Keep business content and return a new native copy.
Visual acceptance requires every rendered page and the native output; content checks
alone do not establish it. Never substitute generation or another brand for an
unsupported profile. Brand-specific shortcuts call the same shared worker.
