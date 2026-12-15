#!/usr/bin/env node
// Package this checkout: harness-brand-<version>-mac.zip, with the skill folder harness-brand/ at its
// root, and harness-brand-<version>-mac.zip.sha256 beside it ("<sha256>  <zip name>"). Harness Brand is
// installed from the repository's main branch; the ZIP is for a computer that cannot clone it.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, statSync, writeFileSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { sha256 } from './lib/pack/check.mjs';
import { SHIPPED, shipped } from './lib/install.mjs';
import { writeZip } from './lib/zip.mjs';
import { VERSION } from './version.mjs';

const ROOT = fileURLToPath(new URL('..', import.meta.url));

const git = (root, ...args) => spawnSync('git', args, { cwd: root, encoding: 'utf8' });

/** Every shipped file, as [path inside the release, absolute path], in a stable order: the files
 *  Git tracks when this is a Git checkout, so nothing stray is shipped, and only when they are as
 *  they are at HEAD, so a release is always a commit that can be found again. */
function releaseFiles(root = ROOT) {
  const tracked = git(root, 'ls-files', '-z', '--', ...SHIPPED);
  if (tracked.status === 0 && tracked.stdout) {
    const changed = git(root, 'status', '--porcelain', '--', ...SHIPPED);
    if (changed.status !== 0 || changed.stdout) throw new Error(`These files are not as they are at HEAD, so nothing was packaged. Commit them or move them aside:\n${changed.stdout || changed.stderr}`);
    return tracked.stdout.split('\0').filter(path => path && shipped(path)).sort().map((path) => [path, join(root, path)]);
  }
  const found = [];
  const walk = (place) => {
    if (statSync(place).isDirectory()) {
      for (const name of readdirSync(place).sort()) if (!name.startsWith('.') && shipped(relative(root, join(place, name)))) walk(join(place, name));
    } else {
      found.push([relative(root, place).split(sep).join('/'), place]);
    }
  };
  for (const name of SHIPPED) if (existsSync(join(root, name))) walk(join(root, name));
  return found;
}

export function main(args) {
  const { values } = parseArgs({ args, options: { output: { type: 'string', default: join(ROOT, 'dist') } } });
  const output = resolve(values.output);
  const files = releaseFiles();
  const head = git(ROOT, 'rev-parse', 'HEAD');
  mkdirSync(output, { recursive: true });
  const name = `harness-brand-${VERSION}-mac.zip`;
  const archive = writeZip(files.map(([path, place]) => [`harness-brand/${path}`, readFileSync(place)]));
  writeFileSync(join(output, name), archive);
  writeFileSync(join(output, `${name}.sha256`), `${sha256(archive)}  ${name}\n`);
  console.log(JSON.stringify({ version: VERSION, commit: head.status === 0 ? head.stdout.trim() : null, zip: join(output, name), sha256: sha256(archive), files: files.length }, null, 2));
  return 0;
}

if (process.argv[1] && realpathSync(resolve(process.argv[1])) === realpathSync(fileURLToPath(import.meta.url))) {
  try { process.exitCode = main(process.argv.slice(2)); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
