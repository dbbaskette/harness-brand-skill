import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// SKILL.md says to run every command from Harness Brand's own folder, so a script a guide names must be there.
const ROOT = new URL('../', import.meta.url);
const GUIDES = ['SKILL.md', 'README.md', ...readdirSync(new URL('references/', ROOT)).filter((name) => name.endsWith('.md')).map((name) => `references/${name}`)];

test('every script a guide tells the reader to run is in Harness Brand\'s folder', () => {
  let found = 0;
  for (const guide of GUIDES) {
    for (const [, script] of readFileSync(new URL(guide, ROOT), 'utf8').matchAll(/(?:node|python3) (?:<Harness Brand>\/)?(scripts\/[\w.-]+)/g)) {
      assert.ok(existsSync(fileURLToPath(new URL(script, ROOT))), `${guide} runs ${script}`);
      found += 1;
    }
  }
  assert.ok(found > 5);
});

test('a document run names its brand, and the worker\'s help names guides that exist', () => {
  for (const guide of GUIDES) {
    for (const line of readFileSync(new URL(guide, ROOT), 'utf8').split('\n').filter((each) => /harness-brand\.mjs rebrand run /.test(each))) assert.match(line, / --brand /, guide);
  }
  for (const [, named] of readFileSync(new URL('rebrand/scripts/brand.py', ROOT), 'utf8').matchAll(/see (references\/[\w.-]+)/g)) assert.ok(existsSync(new URL(named, ROOT)), named);
  assert.match(readFileSync(new URL('references/document-templates.md', ROOT), 'utf8'), /--layout/);
});
