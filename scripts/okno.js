"use strict";
/**
 * Společný základ testů: otevře hru ve skrytém okně s prázdným profilem,
 * zastaví její smyčku a zvuk a dovolí v ní spouštět kód.
 */
const { app, BrowserWindow } = require("electron");
const path = require("node:path"), fs = require("node:fs"), os = require("node:os");
app.setPath("userData", fs.mkdtempSync(path.join(os.tmpdir(), "mnau-test-")));

let oken = 0;
async function otevri() {
  const w = new BrowserWindow({ show: false, webPreferences: { backgroundThrottling: false, partition: "test" + oken++ } });
  await w.loadFile(path.join(__dirname, "..", "game", "index.html"));
  await w.webContents.executeJavaScript("window.requestAnimationFrame = () => 0; Snd.muted = true; 0");
  return kod => w.webContents.executeJavaScript(kod);
}

/** `fn` vrátí seznam [prošlo, popis]; vypíše se a podle něj skončí proces. */
function test(fn) {
  app.whenReady().then(() => fn(otevri)).then(vysledky => {
    for (const [ok, popis] of vysledky) console.log((ok ? "✓ " : "✗ ") + popis);
    app.exit(vysledky.every(([ok]) => ok) ? 0 : 1);
  }).catch(e => { console.error(e); app.exit(1); });
}

module.exports = { app, otevri, test };
