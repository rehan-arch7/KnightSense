import { copyFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const stockfishRoot = dirname(require.resolve('stockfish/package.json'));
const source = resolve(stockfishRoot, 'src');
const target = resolve('public/stockfish');
mkdirSync(target, { recursive: true });
for (const name of ['stockfish-nnue-16-single.js', 'stockfish-nnue-16-single.wasm', 'nn-5af11540bbfe.nnue']) {
  const from = resolve(source, name);
  if (!existsSync(from)) throw new Error(`Stockfish asset missing: ${from}`);
  copyFileSync(from, resolve(target, name));
}
copyFileSync(resolve(stockfishRoot, 'license.txt'), resolve(target, 'LICENSE.txt'));
