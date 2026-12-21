// BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
// Reads a JSON array of LaTeX strings on stdin; prints, for each, the symbols KaTeX renders (MathML text, no spacing),
// so two spellings of the same formula (e^{-x^2} vs e^{-x^{2}}, \to vs \rightarrow, \text vs \operatorname) compare equal.
import katex from '../build/node_modules/katex/dist/katex.mjs';

const input = JSON.parse(await new Promise((ok) => {
  let s = '';
  process.stdin.on('data', (d) => (s += d)).on('end', () => ok(s));
}));
const out = input.map((tex) => {
  const src = tex.replace(/\\tag\*?\{[^}]*\}/g, '');
  let html;
  try {
    html = katex.renderToString(src, { output: 'mathml', throwOnError: true, displayMode: true });
  } catch {
    return null;
  }
  return html
    .replace(/<annotation[\s\S]*?<\/annotation>/g, '')
    .replace(/<[^>]+>/g, '')
    .replace(/&[a-z]+;|&#x?[0-9a-f]+;/gi, (e) => ({ '&amp;': '&', '&lt;': '<', '&gt;': '>' })[e] ?? e)
    .replace(/[\s⁡-⁤​]+/g, '');
});
process.stdout.write(JSON.stringify(out));
