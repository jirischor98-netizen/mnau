/** Spustí všechny místní testy najednou:  npm run test:vse */
import { spawn } from "node:child_process";
import electron from "electron";

const testy = ["updater", "sound", "urovne", "pruziny", "obrazovky"];
const vysledky = await Promise.all(testy.map(t => new Promise(hotovo => {
  let out = ""; const p = spawn(electron, [`scripts/test-${t}.js`]);
  p.stdout.on("data", d => out += d); p.on("close", kod => hotovo([t, kod, out]));
})));
for (const [t, kod, out] of vysledky) console.log(`${kod ? "✗" : "✓"} ${t}` + (kod ? "\n" + out : ""));
process.exit(vysledky.some(([, kod]) => kod) ? 1 : 0);
