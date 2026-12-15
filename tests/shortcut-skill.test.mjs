import { test } from 'node:test';
import assert from 'node:assert/strict';
import { shortcutSkill } from '../scripts/rebrand.mjs';

const ROOT = '/Users/someone/Library/Application Support/Harness Brand/current';
const VENV = `"${ROOT}/rebrand/.venv/bin/python3"`;
const SOURCE = "Run from this shortcut's folder:\n\n```sh\npython3 scripts/brand.py 'SOURCE_URL' --review\n```\n\n```sh\npython3 scripts/brand.py 'DOC.docx' --document white-paper-tech --output both\n```\n";

test('a shortcut SKILL.md launches brand.py with the rebranding venv at the stable address', () => {
  const written = shortcutSkill(SOURCE, ROOT);
  assert.equal(written, SOURCE.replaceAll('python3 scripts/brand.py', `${VENV} scripts/brand.py`));
  assert.ok(!/(^|\s)python3 scripts\/brand\.py/m.test(written));
  assert.ok(!written.includes('/versions/'));
  assert.equal((written.match(/\.venv\/bin\/python3" scripts\/brand\.py/g) ?? []).length, 2);
});

test('rewriting a shortcut SKILL.md again changes nothing', () => {
  const once = shortcutSkill(SOURCE, ROOT);
  assert.equal(shortcutSkill(once, ROOT), once);
});

test('a shortcut that still sends documents to the section that moved is pointed at document-templates.md', () => {
  const old = 'Then follow "A document in a brand template" in\n`references/rebranding.md`: report the title.\n';
  const written = shortcutSkill(old, ROOT);
  assert.equal(written, 'Then follow `references/document-templates.md`: report the title.\n');
  assert.equal(shortcutSkill(written, ROOT), written);
  const workflow = 'Read the shared rebranding workflow through `references/rebranding.md`.\n';
  assert.equal(shortcutSkill(workflow, ROOT), workflow);
});

test('a shortcut SKILL.md without the plain command is written unchanged', () => {
  for (const text of ['# Brand\n\nNo launcher here.\n', `${VENV} scripts/brand.py 'X'\n`, '"/opt/bundle/bin/python3" scripts/brand.py X\n', '']) {
    assert.equal(shortcutSkill(text, ROOT), text);
  }
});

test('by default the shortcut names the installed or checkout address of this Harness Brand', async () => {
  const { ROOT: own } = await import('../scripts/lib/address.mjs');
  assert.ok(shortcutSkill('python3 scripts/brand.py X', undefined).startsWith(`"${own}/rebrand/.venv/bin/python3" scripts/brand.py`));
});
