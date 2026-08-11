#!/usr/bin/env node
/**
 * Vyrobí release/manifest.json z obsahu složky game/.
 *
 * Postup vydání nové verze hry:
 *   1) uprav game/index.html
 *   2) zvedni číslo v game/version.json  (např. 1.0.0 → 1.1.0)
 *   3) npm run release:game
 *   4) git add -A && git commit -m "hra 1.1.0" && git push
 *
 * Aplikace u přítelkyně si toho při dalším spuštění všimne, stáhne to
 * na pozadí a nabídne restart.
 */

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const pkg = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
const cfg = pkg.mnau;

const gameDir = path.join(root, "game");
const gameVersion = JSON.parse(fs.readFileSync(path.join(gameDir, "version.json"), "utf8")).version;

/** Všechny soubory ve složce game/, včetně podsložek. */
function walk(dir, base = "") {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (e.name.startsWith(".")) continue;
    const rel = base ? `${base}/${e.name}` : e.name;
    const abs = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(abs, rel));
    else out.push({ rel, abs });
  }
  return out;
}

const files = walk(gameDir).map(({ rel, abs }) => {
  const buf = fs.readFileSync(abs);
  return {
    path: rel,
    url: `https://raw.githubusercontent.com/${cfg.owner}/${cfg.repo}/${cfg.branch}/game/${rel}`,
    sha256: crypto.createHash("sha256").update(buf).digest("hex"),
    bytes: buf.length
  };
});

if (!files.some(f => f.path === "index.html")) {
  console.error("✗ game/index.html chybí — bez něj se hra nespustí.");
  process.exit(1);
}

const manifest = {
  gameVersion,
  appVersion: pkg.version,
  appDownloadUrl: cfg.releasesUrl,
  published: new Date().toISOString(),
  files
};

const outDir = path.join(root, "release");
fs.mkdirSync(outDir, { recursive: true });
const outFile = path.join(outDir, "manifest.json");

// varování, když se zapomnělo zvednout číslo verze
if (fs.existsSync(outFile)) {
  const prev = JSON.parse(fs.readFileSync(outFile, "utf8"));
  const zmena = JSON.stringify(prev.files.map(f => f.sha256)) !== JSON.stringify(files.map(f => f.sha256));
  if (zmena && prev.gameVersion === gameVersion) {
    console.error(`✗ Hra se změnila, ale verze je pořád ${gameVersion}.`);
    console.error("  Zvedni číslo v game/version.json, jinak aktualizaci nikdo nedostane.");
    process.exit(1);
  }
}

fs.writeFileSync(outFile, JSON.stringify(manifest, null, 2) + "\n");

const kb = (files.reduce((s, f) => s + f.bytes, 0) / 1024).toFixed(1);
console.log(`✓ release/manifest.json — hra ${gameVersion}, aplikace ${pkg.version}`);
for (const f of files) console.log(`    ${f.path.padEnd(24)} ${(f.bytes / 1024).toFixed(1)} kB  ${f.sha256.slice(0, 12)}…`);
console.log(`  celkem ${kb} kB`);
console.log("\n  Teď stačí: git add -A && git commit -m \"hra " + gameVersion + "\" && git push");
