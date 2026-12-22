"use strict";
/**
 * Vykreslí se všechno bez chyby?  npm run test:obrazovky
 * Každé save() v kreslení musí mít své restore(). Jedno navíc rozhodí všechno,
 * co se kreslí potom — takhle se ve verzi 2.0.1 rozjela pohlednice.
 */
const { test } = require("./okno.js");

const TEST = String.raw`(() => {
  const chyby = new Set(), C = CanvasRenderingContext2D.prototype, { save, restore } = C; let n = 0, min = 0, celkem = 0;
  C.save = function () { n++; return save.call(this); };
  C.restore = function () { n--; min = Math.min(min, n); return restore.call(this); };
  const zkus = (co, fn) => { n = min = 0; celkem++; try { fn(); } catch (e) { chyby.add(co + ": " + e.message); return; } if (n || min < 0) chyby.add(co + ": nesedí save/restore"); };
  VARIANTS.forEach((v, kabat) => { for (const sed of [0, 1]) for (const smer of [-1, 0, .7]) for (const air of [0, 1, -1]) for (const blink of [false, true]) for (const cepice of [false, true])
    zkus("kočka " + v.name, () => drawCat(100, 100, 1, { kabat, sed, smer, air, blink, cepice, t: 1 })); });
  for (const vicka of [0, .4, 1]) for (const slape of [0, 1]) zkus("drbaná kočka", () => drawCat(100, 100, 1, { t: 1, sed: 1, drbani: { x: 2, y: 1, rot: .2, usi: 1, vicka, ocas: .7, slape } }));
  // drbání v menu: hlava se líbí, břicho ji naštve
  const drbej = (x, y, s) => { drbani.drzi = true; for (let i = 0; i < s*60; i++) { mysX = x + Math.sin(i/5)*12; mysY = y; drbani.tah += 12; zkus("drbání", () => drawMenu(100 + (cas0 += 1/60))); } drbani.drzi = false; };
  let cas0 = 0; drawMenu(100); drbej(212, 255, 2); if (drbani.slast < .9) chyby.add("drbání hlavy se kočce nelíbí");
  drbani.slast = 0; let uraz = false; for (let i = 0; i < 8 && !uraz; i++) { drbej(205, 345, .5); uraz = drbani.sek > 0; } if (!uraz) chyby.add("za drbání břicha kočka nesekne");
  for (let i = 0; i < 60; i++) zkus("seknutí", () => drawMenu(100 + (cas0 += 1/60))); if (drbani.sek || !drbani.uraz) chyby.add("po seknutí se kočka neurazí");
  Object.assign(drbani, { uraz: 0, slast: 0, nervy: 0, textT: 0, cast: [] });
  postup.odemceno = LEVELS.length-1;
  LEVELS.forEach((L, i) => {
    loadLevel(i, false); vybrana = i;
    for (const [co, fn] of [["svět", drawWorld], ["lišta", drawHUD], ["pohlednice", drawIntro], ["zásah", drawHurtScreen], ["pauza", drawPause], ["menu", () => drawMenu(1)]]) zkus(co + " – " + L.name, fn);
    vyhodnot(); zkus("záznam – " + L.name, drawClear);
  });
  zkus("závěr", () => drawWin(1));
  return { celkem, chyby: [...chyby] };
})()`;

test(async otevri => {
  const { celkem, chyby } = await (await otevri())(TEST);
  return [...chyby.map(c => [false, c]), [!chyby.length, celkem + " kreseb bez chyby"]];
});
