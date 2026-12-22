"use strict";
/**
 * Fungují pružiny?  npm run test:pruziny
 * 1) Kočka přes každou přejde chůzí i během, zleva i zprava a s různým
 *    krokem. Musí ji to vystřelit a nesmí skončit zaseknutá v zemi.
 * 2) Z každé jeskyně ji pružina vynese ven aspoň na jednu stranu.
 */
const { test } = require("./okno.js");

const PRECHOD = String.raw`(() => {
  const chyby = []; let n = 0;
  const vZemi = () => { const x = Math.floor(player.x/TILE); return tileAt(x, Math.floor((player.y-6)/TILE)) === "#" || tileAt(x, Math.floor((player.y-28)/TILE)) === "#"; };
  for (let L = 0; L < LEVELS.length; L++) {
    loadLevel(L, false); game.state = S.PLAY; game.lvl.ents = [];
    for (const p of [...game.lvl.pruziny]) for (const m of [-1, 1]) for (const v of [60, 180, 300, 450]) for (const posun of [0, .7, 1.9, 3.1]) {
      respawn(true);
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

const JESKYNE = String.raw`(() => {
  const chyby = []; let n = 0;
  for (let L = 0; L < LEVELS.length; L++) {
    loadLevel(L, false); game.state = S.PLAY; game.lvl.ents = [];
    for (const p of game.lvl.pruziny) {
      if (!game.lvl.stena[p.y/TILE-1][p.x/TILE]) continue;      // tahle je venku
      let ven = false;
      for (const m of [-1, 1]) {
        respawn(true); player.x = p.x + 20; player.y = p.y - 2; player.onGround = false;
        for (let i = 0, vrchol = false; i < 1400; i++) {
          if (player.vy >= 0 && i > 30) vrchol = true;
          keys.ArrowLeft = vrchol && m < 0; keys.ArrowRight = vrchol && m > 0;
          updatePlay(1/120);
          if (vrchol && player.onGround) { ven = ven || player.y < p.y - 100; break; }
        }
      }
      n++; if (!ven) chyby.push("úroveň " + (L+1) + " x=" + p.x/TILE + ": z jeskyně se nedá ven");
    }
  }
  return { n, chyby };
})()`;

test(async otevri => {
  const vysledek = async (kod, co) => { const { n, chyby } = await (await otevri())(kod); return [...chyby.slice(0, 8).map(c => [false, c]), [!chyby.length, `${n - chyby.length} z ${n} ${co}`]]; };
  return (await Promise.all([vysledek(PRECHOD, "přechodů přes pružinu v pořádku"), vysledek(JESKYNE, "jeskyní má cestu ven")])).flat();
});
