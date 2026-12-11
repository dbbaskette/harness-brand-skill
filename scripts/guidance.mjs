// harness-brand guidance: Harness Slides' public slide guidance for a deck, started or resumed in
// the deck's project, with the brand's own entry, review guide, checkpoints and, once a brand is
// named, the worker guidance a studio forwards to every composer unchanged.
import { parseArgs } from 'node:util';
import { CLI, ROOT, place } from './lib/address.mjs';
import { choose, dataFolder } from './lib/worker/brands.mjs';
import { buildContract } from './lib/worker/contract.mjs';
import { slidesModule } from './lib/worker/slides.mjs';
import { workerText } from './lib/worker/looks.mjs';
import { VERSION } from './version.mjs';

const USAGE = 'Usage: harness-brand guidance start|resume --skill slides --project DIR [--task ID] [--brand BRAND [--variant VARIANT]]';

// One line each; entry (references/harness-slides.md) gives them in full.
const CHECKPOINTS = [
  'Intake: the brand, live talk or handout, and the research offer, settled once before the draft.',
  'Draft approval: the person approves what the deck says, as a whole.',
  'Look: the person picks a rendered look sample before the first build; entry says when it is skipped or unrendered.',
  'Final acceptance: the person accepts the rendered native deck after the brand audit and review.',
];

async function brandBlock(chosen) {
  const brands = dataFolder();
  const data = brands ? ` --data "${brands}"` : '';
  const brand = chosen ? `--brand ${chosen.id} --variant ${chosen.variant}` : '--brand BRAND';
  // Every path here names Harness Brand by its stable address (see lib/address.mjs), so a caller
  // may keep these commands across an update.
  const block = {
    runtime: ROOT,
    runtimeVersion: VERSION,
    entry: place('references/harness-slides.md'),
    review: place('references/slide-review.md'),
    commands: {
      contract: `node "${CLI}" contract export --medium slides ${brand} --delivery live|reading --output NEW_DIR${data}`,
      icons: `node "${CLI}" icons ${brand} --query "<concept>" --limit 3${data}`,
      layouts: `node "${CLI}" layouts ${brand}${data}`,
      look: `node "${CLI}" look samples ${brand} --outline outline.json --output NEW_DIR [--preview google|local]${data}; then node "${CLI}" look choose --samples DIR --choice ID --words "<the person's words>" --outline outline.json --write NEW_OUTLINE [--unrendered]`,
      audit: `node "${CLI}" presentation ${brand} --file deck.pptx --json${data}`,
    },
    checkpoints: CHECKPOINTS,
    instructions: 'Read entry first. A studio may host these checkpoints in its own interface; Harness Brand defines them and none is skipped. Forward worker unchanged to every composer: it carries the brand direction, composer rules and icon search.',
  };
  if (!chosen) return { ...block, select: 'Name the deck\'s brand with --brand BRAND [--variant VARIANT] to receive the worker guidance and deck direction. Harness Brand assumes none.' };
  const contract = await buildContract(chosen, { medium: 'slides' });
  return { ...block, recipes: contract.design.references.guide, identity: contract.identity, deckDirection: contract.design.slides.deck,
    worker: workerText(contract) };
}

export async function main(args) {
  const { values, positionals } = parseArgs({ args, allowPositionals: true, options: { skill: { type: 'string' }, project: { type: 'string' },
    task: { type: 'string' }, brand: { type: 'string' }, variant: { type: 'string' } } });
  const [action, ...extra] = positionals;
  if (!action) {
    console.log(`${USAGE}\nStarts or resumes Harness Slides' public guidance in the deck's project. With --brand, the result carries the brand's worker guidance and deck direction.`);
    return 0;
  }
  if (extra.length || !['start', 'resume'].includes(action) || values.skill !== 'slides') throw new Error(`Choose guidance start or resume, with --skill slides.\n${USAGE}`);
  if (!values.project || (action === 'resume') !== Boolean(values.task)) throw new Error(`Give --project, and --task only with resume.\n${USAGE}`);
  if (values.variant && !values.brand) throw new Error('--variant needs --brand.');
  // An unknown brand is refused before any guidance task starts.
  const chosen = values.brand ? choose(dataFolder(), values.brand, values.variant) : null;
  if (chosen && !chosen.brand.variants[chosen.variant].slides) {
    const documents = chosen.brand.documents?.length ? `, or a document in its templates (harness-brand documents --brand ${chosen.id})` : '';
    throw new Error(`The ${chosen.name} brand has no slides: its ${chosen.variant} variant has no slide template, so it cannot guide a deck. `
      + `Choose a brand or variant with slides (harness-brand brands lists them), or use ${chosen.name} for a blog (harness-brand contract export --medium blog)${documents}.`);
  }
  // Harness Slides names its own runtime: no folder is passed in, so the `runtime` it returns is
  // the one installed now, at the address it keeps across updates. Its result is passed on whole,
  // with the `notice` it adds when saved work continues on another version than it started on.
  const helper = await slidesModule('scripts/sync-guidance.mjs');
  const result = action === 'start' ? await helper.start({ project: values.project })
    : await helper.resume({ project: values.project, task: values.task });
  result.brand = await brandBlock(chosen);
  console.log(JSON.stringify(result, null, 2));
  return 0;
}
