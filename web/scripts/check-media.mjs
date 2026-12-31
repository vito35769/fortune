import { existsSync, readFileSync } from 'node:fs';
const root = new URL('../', import.meta.url);
const path = ['media-manifest.json', 'bundled-scenes.json']
  .map(name => new URL('src/.cache/' + name, root))
  .find(url => existsSync(url));
if (!path) process.exit(0);
const {scenes} = JSON.parse(readFileSync(path, 'utf8'));
const complete = scenes.map(s => s.name).join(',') === 'home,daily,weekly,monthly'
  && scenes.every(scene => ['desktop', 'mobile', 'poster'].every(key =>
    scene[key]?.startsWith('/assets/scenes/') && existsSync(new URL('public' + scene[key], root))));
if (!complete) {
  console.error('Incomplete scene set. Regenerate the bundled scenes or rerun the local video importer.');
  process.exit(1);
}
