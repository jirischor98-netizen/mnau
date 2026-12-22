"use strict";
/**
 * Přejde kočka po zemi přes každou pružinu?  npm run test:pruziny
 * Zkouší chůzi i rozběh, zleva i zprava a s různým krokem, aby na pružinu
 * došlápla pokaždé jinak. Musí ji to vystřelit a nesmí skončit v zemi.
 */
const { app, BrowserWindow } = require("electron");
const path = require("node:path"), fs = require("node:fs"), os = require("node:os");
app.setPath("userData", fs.mkdtempSync(path.join(os.tmpdir(), "mnau-pruziny-")));

const TEST = String.raw`(() => {
  requestAnimationFrame = () => 0; Snd.muted = true;
  const chyby = []; let n = 0;
  const vZemi = () => { const x = Math.floor(player.x/TILE); return tileAt(x, Math.floor((player.y-6)/TILE)) === "#" || tileAt(x, Math.floor((player.y-28)/TILE)) === "#"; };
  for (let L = 0; L < LEVELS.length; L++) {
    loadLevel(L, false);
    for (const p of [...game.lvl.pruziny]) for (const m of [-1, 1]) for (const v of [60, 180, 300, 450]) for (const posun of [0, .7, 1.9, 3.1]) {
      loadLevel(L, false); game.state = S.PLAY; game.lvl.ents = [];
      player.x = p.x + 20 - m*(38 + posun); player.y = p.y; player.onGround = true; player.facing = m;
      let odraz = false, zem = false;
      for (let i = 0; i < 200; i++) {
        if (!odraz) { player.vx = m*v; player.rozbeh = v > 300 ? 1 : 0; }
        keys.ArrowRight = m > 0; keys.ArrowLeft = m < 0;
        updatePlay(1/120);
        if (player.vy < -900) odraz = true;
        if (vZemi()) { zem = true; break; }
        if (odraz && player.vy > 0) break;
      }
      n++;
      if (!odraz || zem) chyby.push("úroveň " + (L+1) + " x=" + p.x/TILE + (m > 0 ? " →" : " ←") + " " + v + " px/s: " + (zem ? "zasekla se v zemi" : "neodrazila se"));
    }
  }
  return { n, chyby };
})()`;

app.whenReady().then(async () => {
  const w = new BrowserWindow({ show: false });
  await w.loadFile(path.join(__dirname, "..", "game", "index.html"));
  const { n, chyby } = await w.webContents.executeJavaScript(TEST);
  for (const c of chyby.slice(0, 8)) console.log("✗ " + c);
  console.log((chyby.length ? "✗ " : "✓ ") + (n - chyby.length) + " z " + n + " přechodů přes pružinu v pořádku");
  app.exit(chyby.length ? 1 : 0);
});
