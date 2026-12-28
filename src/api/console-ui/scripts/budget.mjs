// Fails the build if the shipped console grows past its size budget (gzip).
// Run after `npm run build`.
import { readdirSync, readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const assets = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "app", "console", "assets");
const BUDGET = { js: 110 * 1024, css: 15 * 1024 };
const files = readdirSync(assets);
const totals = { js: 0, css: 0 };

for (const name of files) {
  const m = name.match(/\.(js|css)$/);
  if (!m) continue;
  const gz = gzipSync(readFileSync(join(assets, name))).length;
  totals[m[1]] += gz;
  console.log(`${name}  ${(gz / 1024).toFixed(1)} kB gzip`);
}

let failed = false;
for (const kind of ["js", "css"]) {
  const limit = BUDGET[kind];
  const ok = totals[kind] <= limit;
  console.log(`${kind.toUpperCase()} total ${(totals[kind] / 1024).toFixed(1)} kB gzip / budget ${(limit / 1024).toFixed(0)} kB — ${ok ? "ok" : "OVER"}`);
  if (!ok) failed = true;
}
if (failed) {
  console.error("Console bundle is over budget.");
  process.exit(1);
}
