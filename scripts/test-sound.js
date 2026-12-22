"use strict";
/**
 * Změří mňouknutí:  npm run test:sound
 * Každou náladu vyrenderuje do paměti a zkontroluje, že má melodii (výška se
 * hýbe tak, jak má), otevírá a zavírá tlamu (jas zvuku stoupne a klesne),
 * neořezává se, nelupne a není utnutá.
 */
const { test } = require("./okno.js");

const MERENI = String.raw`(async () => {
  const out = [], sr = 44100;
  Snd.muted = false; Math.random = () => .5;
  for (let i = 0; i < 100 && !Snd.sample; i++) { if (!Snd.ctx) Snd.init(); await new Promise(r => setTimeout(r, 50)); }
  for (const [nalada, verze] of Object.entries(NALADY)) for (let v = 0; v < verze.length; v++) {
    const vsechny = NALADY[nalada]; NALADY[nalada] = [vsechny[v]];
    const c = new OfflineAudioContext(1, sr*1.6, sr); Snd.ctx = c; Snd.vystup = () => c.destination; Snd.natazene = {};
    const L = Snd.meow(nalada, .2); NALADY[nalada] = vsechny;
    const x = (await c.startRendering()).getChannelData(0), W = 2048, okna = [];
    for (let k = 0; k < 9; k++) {
      const s = Math.floor(L*sr*(k+.5)/9 - W/2), w = x.subarray(Math.max(0, s), Math.max(0, s) + W); let e = 0, d = 0;
      for (let i = 1; i < W; i++) { e += w[i]**2; d += (w[i]-w[i-1])**2; }
      let nej = 0, lag = 0; for (let l = Math.floor(sr/1250); l < sr/330; l++) { let a = 0, p = 0, q = 0; for (let i = 0; i < W-l; i += 2) { a += w[i]*w[i+l]; p += w[i]**2; q += w[i+l]**2; } a /= Math.sqrt(p*q) + 1e-9; if (a > nej + .03) { nej = a; lag = l; } }
      okna.push({ hlas: Math.sqrt(e/W), jas: Math.sqrt(d/(e+1e-9))*sr/6.283, ton: lag ? sr/lag : 0 });
    }
    let spicka = 0, konec = 0; const K = Math.floor(L*sr); for (const a of x) spicka = Math.max(spicka, Math.abs(a)); for (let i = K-200; i < K; i++) konec = Math.max(konec, Math.abs(x[i]));
    out.push({ jmeno: nalada + " " + (v+1), L, spicka, konec, okna, vyska: vsechny[v].vyska });
  }
  return out;
})()`;

test(async otevri => (await (await otevri())(MERENI)).map(m => {
  const ton = m.okna.map(o => Math.round(o.ton)), jas = m.okna.map(o => Math.round(o.jas)), vady = [];
  const smer = m.vyska[m.vyska.length-1] - m.vyska[0], stred = Math.max(...jas.slice(2, 7));
  if (m.spicka > .95 || m.spicka < .04) vady.push("špatná hlasitost");
  if (m.konec > m.spicka*.12) vady.push("je utnutá");
  if (Math.abs(smer) > .15 && Math.sign(ton[7] - ton[1]) !== Math.sign(smer)) vady.push("melodie jde opačně");
  if (Math.max(...ton) - Math.min(...ton) < 90) vady.push("plochý tón");
  if (jas[8] > stred*.95) vady.push("na konci nezavře tlamu");
  return [!vady.length, `${m.jmeno}: ${m.L.toFixed(2)} s, špička ${m.spicka.toFixed(2)}, tón ${ton.join(" ")} Hz, jas ${jas.join(" ")}` + (vady.length ? " — " + vady.join(", ") : "")];
}));
