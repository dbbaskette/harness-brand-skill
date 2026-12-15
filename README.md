# Harness Brand

Use your organization's branding with Claude Code, Codex, and compatible studios.
Harness Brand reads local **brand packs** to supply colors, fonts, templates, icons
and writing guidance for slides, blogs and infographics. It also rebrands existing
Google Slides and Docs while preserving their business content.

The public project contains the tools. **You provide the brands** in a separate
folder, which can stay private. No Broadcom account, private repository or Marketing
Studio installation is required.

## Get started

### 1. Install Harness Slides

Branded decks, look samples and brand contracts (for blogs too) need
[Harness Slides](https://github.com/dbbaskette/harness-slides-skill#get-started), 0.15.1 or
newer. Install it first from its own repository. You can skip it if you only list brands,
build packs, or rebrand existing Google files.

### 2. Install Harness Brand

You need Node.js 20 or newer and Git:

```sh
git clone --branch main https://github.com/dbbaskette/harness-brand-skill.git
cd harness-brand-skill
node scripts/install-mac.mjs
```

The installer confirms installation for Claude Code and Codex, then asks for your brands
folder. Paste the **parent folder containing all your brands**, or press Enter to choose it
later. See [your brands folder](#your-brands-folder) for what it holds.

### 3. Ask for a branded deck

Start a new agent session in your project folder and ask, for example:

> Use Harness Brand and our Company brand to create a 10-slide customer deck from brief.md.

The agent drafts the story for your approval, shows rendered looks in your brand to pick
from, then builds and checks the deck. Other things to ask for:

| Want | Ask |
|---|---|
| Restyle a Google Slides deck or Doc | “Rebrand this deck in our Company brand: URL. Don't change the content.” |
| A white paper or solution brief | “Put paper.docx into our Company white paper template.” A Google Doc, `.docx` or `.md` file works. |
| Check a PowerPoint deck | “Audit deck.pptx against our Company brand.” |
| A branded blog or infographic | “Use our Company brand for this blog post.” |
| See what is set up | “Which brands does Harness Brand have, and is anything missing?” |

### Update, or install unattended

`main` is always the version to use; there are no release tags. To update:

```sh
git pull
node scripts/install-mac.mjs --yes
```

Upgrades keep the configured brands folder. `--data FOLDER` sets or replaces it, `--yes`
never prompts, and `--dry-run` previews without changing anything:

```sh
node scripts/install-mac.mjs --yes --data "$HOME/Projects/my-brands"
```

When the folder includes rebranding profiles, the installer also sets up one private
Python 3.11+ environment and verified local asset snapshots. Use `--rebrand skip`
for authoring-only setup. No Google login is started by installation.

## Your brands folder

The folder can be anywhere on your computer. It does not need to be a Git repository.
Each brand has its own prepared pack; icon libraries can be shared:

```text
my-brands/
├── company/
│   ├── pack/                 Brand settings, rules, templates and assets
│   │   ├── brand.json
│   │   └── ...
│   └── sources/              Original brand materials (optional at runtime)
├── product/
│   └── pack/
└── icon-libraries/
    └── company-icons/        Shared library, when referenced by a pack
```

A folder of logos or templates alone is not a ready-to-use pack. Ask the agent to
prepare a brand pack from your source materials using
[the pack-building guide](references/building-a-pack.md). The
[brand-pack format](docs/brand-pack-format.md) and
[icon-library format](docs/icon-library-format.md) describe the required files.
The installer checks that the selected folder contains at least one usable pack.

**Broadcom example:** if you have authorized access to a local `broadcom-brands`
checkout, select that checkout's root. Its Tanzu, VMware, Broadcom and TrueSource
folders follow the same structure; they are not built into Harness Brand.

```sh
node scripts/install-mac.mjs --data "$HOME/Projects/broadcom-brands"
```

The installer remembers a path; it does not copy, publish, fetch or change your
brand assets. If your folder is a Git checkout, you manage updates with Git.
Changes to that folder become available to subsequent commands; previously exported
contracts should be checked before reuse.

## Commands

Your agent runs these for you. To run them yourself, work from the skill folder:

| Command | Purpose |
|---|---|
| `node scripts/harness-brand.mjs brands` | List usable brands and variants |
| `node scripts/harness-brand.mjs documents --brand company` | List a brand's Word document templates |
| `node scripts/harness-brand.mjs data` | Show the active brands folder |
| `node scripts/harness-brand.mjs data --set "/path/to/my-brands"` | Change the saved folder |
| `node scripts/harness-brand.mjs doctor` | Check available tools and brand packs |
| `node scripts/harness-brand.mjs --help` | List all commands |

Folder selection, in order: command `--data`, `HARNESS_BRAND_DATA`, the saved folder,
then the default local brands folder. An environment variable overrides the saved
choice; unset it when you want to use that choice. Marketing Studio can supply its
selected folder through this variable.

For a managed copy instead of a pointer, `data --install FOLDER` copies brands into
`~/Library/Application Support/Harness Brand/brands` on macOS. It does not override
another configured folder. Linux uses `~/.local/share/harness-brand/brands`.

## Existing decks and documents

One shared worker handles content-preserving rebranding. The selected brand supplies
its rules, template and review criteria through a `rebrand/` profile next to `pack/`.
See [the workflow](references/rebranding.md) and [profile format](docs/rebranding-profile-format.md).

```sh
node scripts/harness-brand.mjs rebrand run 'GOOGLE_FILE_URL' --brand company --review
node scripts/harness-brand.mjs rebrand status --brand company
```

A run prints a short result and saves a readable `report.md`. Add `--json` to print the
whole record.

### White papers and solution briefs

A pack can hold Word templates, listed under `documents` in `brand.json` and stored in
`templates/documents/`, and in the brand's rebranding profile. Name one to put a document into it instead of restyling the
document in place. The source can be a Google Doc or a local `.docx` or `.md`; ask for a
Word file, a Google Doc, or both:

```sh
node scripts/harness-brand.mjs rebrand run 'GOOGLE_DOC_URL' --brand company --document white-paper-tech --output both
```

The source is only read. The result is named `<source>-<brand>-branded`. Its words go into
the template's styles behind the template's cover, headers, footers and back page. The Word file is the faithful output; Google Docs
keeps the words, styles, tables and pictures but can drop page furniture such as a footer logo.
See [document templates](references/document-templates.md) for sidebars and icon rows.

### What rebranding needs

Use your existing gcloud login with Drive access. If needed, run
`gcloud auth login --enable-gdrive-access --force`. No Cloud project or gws setup
is required. Local visual review needs LibreOffice and Poppler. Material Icons conversion on
macOS also needs FriBiDi (`brew install fribidi`); setup reports when it is missing. The reviewer uses
the calling Codex or Claude Code login with authorization for that document.

Brand-specific shortcuts can be installed from a profile. They all call the same
worker: no separate brand repositories or formatting engines are needed. To replace
old brand-skill symlinks during migration:

```sh
node scripts/install-mac.mjs --yes --data "$HOME/Projects/broadcom-brands" --replace-brand-shortcuts
```

The example data currently provides focused rebranding for Tanzu, Broadcom and
TrueSource. VMware remains available for authoring; its focused rebranding profile
has not been validated. The older `apply-brand` implementation remains in the private archived history;
it is not part of this public project.

Rebranding works from a verified snapshot of each brand profile, taken by
`rebrand setup` (which each install runs). After reviewing changes in your brands folder,
run `rebrand setup` to adopt them. Jobs never silently fetch new branding. A run given no
`--run-dir` keeps its report and files in `rebrand-runs/` beside `current`, where an
update leaves them.

## How updates are installed

The installer keeps Harness Brand in `~/Library/Application Support/Harness Brand` on a
Mac (`~/.local/share/harness-brand` on Linux): one copy in a folder under `versions/`, and
`current`, a link to it. The skills folders of Claude Code, Codex and `~/.agents` link to
`current`, and so does every brand shortcut.

Each install replaces the copy before it. Once `current` points at the new copy, every
other folder in `versions/` is removed, and any skill link that led into one is moved onto
`current`. A link or folder in a skills folder that is not Harness Brand's is left as it
is and named in what the installer prints, as is a folder it could not remove.

Nothing names a version folder. The commands in an exported contract, the commands and
paths `guidance` returns, `doctor` and `rebrand status` all give
`…/Harness Brand/current/…`, so they keep working after an update and run the new code.
Contracts, looks and decks started before an update carry on after it.

Rebranding's Python environment, brand snapshots and shortcuts belong to the installed
copy, so each install sets them up again. If one did not (`--rebrand skip`, or no network
for Python packages), the rebranding commands refuse and name the one command to run:
`node "…/Harness Brand/current/scripts/harness-brand.mjs" rebrand setup`.

## Development

[SKILL.md](SKILL.md) contains the agent instructions. Run `npm test` and `python3 -m unittest discover -s rebrand/tests -v` for the public
suites (the second with the Python that has the worker's packages, such as
`rebrand/.venv/bin/python3` after `rebrand setup`). Changes are merged to `main`, which is
what people install; raise `version` in `package.json` with each change others rely on, so
a floor such as "1.4.0 or newer" can be checked. `node scripts/package.mjs` writes the
checkout as one ZIP with its checksum, for a computer that cannot clone the repository. It ships
committed files only, so commit first. The installer puts an older version over a newer one only
with `--replace`.
