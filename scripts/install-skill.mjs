#!/usr/bin/env node
// Install Harness Brand for Claude Code and Codex from this folder, a checkout of the
// repository's main branch. Never prompts.
// --research is accepted, as Marketing Studio's installers pass it, and nothing is done with it.
import { existsSync, realpathSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { install, installedVersion, plan } from './lib/install.mjs';
import { checkedData, findData } from './lib/worker/brands.mjs';
import { findSlides } from './lib/worker/slides.mjs';
import { installShortcuts, profiles, setUpRuntime } from './rebrand.mjs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { VERSION } from './version.mjs';

export function run(args, { confirm, askData } = {}) {
  const { values } = parseArgs({ args, options: { yes: { type: 'boolean', default: false }, replace: { type: 'boolean', default: false },
    'dry-run': { type: 'boolean', default: false }, data: { type: 'string' }, rebrand: { type: 'string', default: 'auto' }, 'replace-brand-shortcuts': { type: 'boolean', default: false }, help: { type: 'boolean', default: false }, research: { type: 'string', default: 'skip' } } });
  if (values.help) {
    console.log('Usage: node scripts/install-mac.mjs [--data FOLDER] [--yes] [--dry-run] [--replace] [--rebrand auto|skip] [--replace-brand-shortcuts]');
    console.log('Choose the parent folder containing <brand>/pack/ directories. Without --data, keep the configured folder or ask during an interactive install. Enter to configure later. --yes never prompts.');
    return 0;
  }
  if (!['auto','skip'].includes(values.rebrand)) throw new Error('Give --rebrand auto or skip.');
  if (!['skip', 'check', 'install'].includes(values.research)) throw new Error('Give --research skip, check or install.');
  if (Number(process.versions.node.split('.')[0]) < 20) throw new Error('Harness Brand needs Node.js 20 or newer.');
  const source = fileURLToPath(new URL('..', import.meta.url));
  if (!values['dry-run'] && confirm && !values.yes && !confirm()) { console.log('Nothing was installed.'); return 1; }
  let data = values.data;
  let replaceData = data !== undefined;
  if (data === undefined) data = findData().folder;
  if (data == null && !values['dry-run'] && !values.yes && askData) {
    data = askData().trim() || undefined;
    replaceData = Boolean(data);
  }
  const checked = data !== undefined && data !== null ? checkedData(data) : null;
  if (checked) console.log(`Brands folder: ${checked.folder} (${checked.brands.join(', ')}).`);
  else console.log('No brands folder selected. Configure later with: node scripts/harness-brand.mjs data --set "/path/to/brands"');
  if (values['dry-run']) {
    for (const step of plan(source)) console.log(`${step.label}: ${step.action}${step.reason ? ` (${step.reason})` : ''} at ${step.root}`);
    return 0;
  }
  // The rebranding runtime, its brand snapshots and the brand shortcuts live with the installed copy, so each
  // install sets them up for the copy it installs: an update before it takes over, so that one that cannot be set
  // up leaves the earlier version working; a first install afterwards, so that authoring works either way.
  const brands = values.rebrand === 'auto' && checked ? profiles(checked.folder) : [];
  const updating = brands.length > 0 && installedVersion() !== null;
  const replace = values['replace-brand-shortcuts'];
  const ready = (each) => {
    try { each(); } catch (error) { throw new Error(`Rebranding could not be set up for Harness Brand ${VERSION}. ${error.message}`); }
  };
  // `runtime` is <shared>/current: what is run from here on, and the only path that is printed.
  const { steps, runtime, shortcuts } = install(source, { replace: values.replace, data: checked?.folder, replaceData, ...(updating && {
    prepare: (root, address) => ready(() => {
      setUpRuntime(root, checked.folder);
      installShortcuts(brands, { replace, root, address, shared: dirname(address) });
    }),
    activate: (root) => ready(() => installShortcuts(brands, { replace, root, shared: dirname(root) })),
  }) });
  if (replaceData && process.env.HARNESS_BRAND_DATA) {
    console.log('HARNESS_BRAND_DATA is set in this shell and overrides the saved folder. Unset it to use the saved choice.');
  }
  const command = join(runtime, 'scripts', 'harness-brand.mjs');
  if (brands.length && !updating) {
    const setup = spawnSync(process.execPath, [command, '--data', checked.folder,
      'rebrand', 'setup', ...(replace ? ['--replace-brand-shortcuts'] : [])], { stdio: 'inherit' });
    if (setup.error || setup.status !== 0) throw new Error(`Harness Brand is installed, but rebranding setup is incomplete. Resolve the reported problem and run it again: node "${command}" rebrand setup`);
  }
  const unset = [...new Set(shortcuts.filter((link) => !existsSync(link)).map((link) => basename(link)))];
  if (unset.length) console.log(`The brand shortcut${unset.length === 1 ? '' : 's'} ${unset.join(', ')} ${unset.length === 1 ? 'is' : 'are'} not set up in this version yet. Set ${unset.length === 1 ? 'it' : 'them'} up with: node "${command}" rebrand setup`);
  try {
    const slides = findSlides();
    console.log(`Harness Slides ${slides.version} is installed at ${slides.root}.`);
  } catch (error) {
    console.log(error.message);
  }
  console.log(`Harness Brand ${VERSION} is installed for ${steps.map((step) => step.label).join(', ')}.`);
  return 0;
}

if (process.argv[1] && realpathSync(resolve(process.argv[1])) === realpathSync(fileURLToPath(import.meta.url))) {
  try { process.exitCode = run(process.argv.slice(2)); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
