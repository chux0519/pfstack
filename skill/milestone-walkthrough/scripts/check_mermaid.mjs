#!/usr/bin/env node
// Parse every ```mermaid block in the given Markdown files with the real
// mermaid library in headless Chrome, the way GitHub will render it.
// Exit 1 and print file:line + the parser message for each broken block.
//   node check_mermaid.mjs comment.md [more.md ...]
// First run: npm install --prefix <this dir> (installs playwright-core + mermaid).
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(join(here, "package.json"));

let chromium, mermaidPath;
try {
  ({ chromium } = require("playwright-core"));
  mermaidPath = require.resolve("mermaid/dist/mermaid.min.js");
} catch {
  console.error(`missing deps: run  npm install --prefix "${here}"`);
  process.exit(2);
}

const files = process.argv.slice(2);
if (!files.length) {
  console.error("usage: check_mermaid.mjs file.md [...]");
  process.exit(2);
}

const blocks = [];
for (const file of files) {
  const lines = readFileSync(file, "utf8").split("\n");
  let start = -1;
  let buf = [];
  lines.forEach((line, i) => {
    if (start < 0 && /^\s*```mermaid\s*$/.test(line)) {
      start = i + 1;
      buf = [];
    } else if (start >= 0 && /^\s*```\s*$/.test(line)) {
      blocks.push({ file, line: start, src: buf.join("\n") });
      start = -1;
    } else if (start >= 0) {
      buf.push(line);
    }
  });
  if (start >= 0) blocks.push({ file, line: start, src: buf.join("\n"), unclosed: true });
}

let browser;
try {
  browser = await chromium.launch({ channel: "chrome" });
} catch {
  browser = await chromium.launch();
}
const page = await browser.newPage();
await page.setContent("<!doctype html><html><body></body></html>");
await page.addScriptTag({ path: mermaidPath });
await page.evaluate(() => window.mermaid.initialize({ startOnLoad: false }));

let bad = 0;
for (const [i, b] of blocks.entries()) {
  if (b.unclosed) {
    console.log(`✗ ${b.file}:${b.line} unclosed mermaid fence`);
    bad++;
    continue;
  }
  const result = await page.evaluate(async ({ src, id }) => {
    try {
      await window.mermaid.parse(src);
      const { svg } = await window.mermaid.render(id, src);
      return { ok: true, size: svg.length };
    } catch (e) {
      return { ok: false, msg: String(e && e.message ? e.message : e) };
    }
  }, { src: b.src, id: `m${i}` });
  if (result.ok) {
    console.log(`✓ ${b.file}:${b.line} (${b.src.split("\n")[0].trim()})`);
  } else {
    console.log(`✗ ${b.file}:${b.line} ${result.msg.split("\n").slice(0, 4).join(" | ")}`);
    bad++;
  }
}
await browser.close();
console.log(`${blocks.length} mermaid block(s), ${bad} broken`);
process.exit(bad ? 1 : 0);
