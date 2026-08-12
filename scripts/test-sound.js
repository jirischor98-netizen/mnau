"use strict";
/**
 * Změří mňouknutí:  npm run test:sound
 *
 * Zvuk se vyrenderuje do bufferu (OfflineAudioContext) a spočítá se, jak se
 * v čase mění jeho spektrum. Skutečné „mňau“ musí mít jasný oblouk —
 * tmavé „m“, otevřené jasné „ňa“, zase tmavé „au“. Když je spektrum plochá
 * čára, zní to jako pípnutí, ne jako kočka.
 */

const { app, BrowserWindow } = require("electron");
const path = require("node:path");

const MERENI = `(async () => {
  const dl = 0.45, sr = 44100;
  const oac = new OfflineAudioContext(1, Math.ceil(sr * (dl + 0.2)), sr);

  // Snd má kontext v obyčejné vlastnosti, takže ho jde pro měření přesměrovat
  Snd.ctx = oac;
  Snd.master = oac.createGain();
  Snd.master.gain.value = 1;
  Snd.master.connect(oac.destination);
  Snd.muted = false;
  Snd.meow(1, dl, 0.26);

  const buf = await oac.startRendering();
  const x = buf.getChannelData(0);

  // špička a ticho
  let peak = 0, energie = 0;
  for (let i = 0; i < x.length; i++) { const a = Math.abs(x[i]); if (a > peak) peak = a; energie += x[i]*x[i]; }

  // rozdělíme na okna a v každém spočítáme těžiště spektra (jednoduchá DFT)
  const OKEN = 9, okno = Math.floor(sr * dl / OKEN);
  const profil = [];
  for (let w = 0; w < OKEN; w++) {
    const start = w * okno;
    let num = 0, den = 0, rms = 0, nejF = 0, nejM = 0;
    for (let f = 200; f <= 3600; f += 50) {
      let re = 0, im = 0;
      for (let n = 0; n < okno; n += 2) {            // krok 2 = rychlejší, pro tvar stačí
        const s = x[start + n] || 0;
        const a = 2 * Math.PI * f * n / sr;
        re += s * Math.cos(a); im -= s * Math.sin(a);
      }
      const mag = Math.sqrt(re*re + im*im);
      num += f * mag; den += mag;
      if (mag > nejM) { nejM = mag; nejF = f; }
    }
    for (let n = 0; n < okno; n++) rms += (x[start+n]||0) ** 2;
    profil.push({
      cas: +(w * dl / OKEN).toFixed(3),
      teziste: Math.round(den ? num/den : 0),
      nejsilnejsi: nejF,
      hlasitost: +Math.sqrt(rms/okno).toFixed(4)
    });
  }
  return { peak: +peak.toFixed(3), energie: +energie.toFixed(2), profil };
})()`;

app.whenReady().then(async () => {
  const win = new BrowserWindow({ show: false, webPreferences: { offscreen: true } });
  await win.loadFile(path.join(__dirname, "..", "game", "index.html"));
  await new Promise(r => setTimeout(r, 800));

  const r = await win.webContents.executeJavaScript(MERENI, true);

  console.log("\nMňouknutí — měření\n");
  console.log("  špička: " + r.peak + (r.peak > 0.99 ? "  ✗ ořezává se!" : r.peak < 0.02 ? "  ✗ skoro ticho!" : "  ✓"));
  console.log("\n  čas     těžiště   nejsilnější   hlasitost");
  for (const p of r.profil) {
    const bar = "█".repeat(Math.round(p.hlasitost * 120));
    console.log(`  ${String(p.cas).padEnd(7)} ${String(p.teziste).padStart(5)} Hz ${String(p.nejsilnejsi).padStart(9)} Hz   ${bar}`);
  }

  const t = r.profil.map(p => p.teziste);
  const zacatek = t[0], vrchol = Math.max(...t), konec = t[t.length - 1];
  const iVrchol = t.indexOf(vrchol);
  console.log("\n  tvar:");
  let chyby = 0;
  const kontrola = (jmeno, ok, detail) => {
    console.log(`   ${ok ? "✓" : "✗"} ${jmeno}${detail ? " — " + detail : ""}`);
    if (!ok) chyby++;
  };
  kontrola("začíná tmavě (zavřená tlama)", zacatek < vrchol * 0.75, `${zacatek} Hz vs vrchol ${vrchol} Hz`);
  kontrola("uprostřed se otevře", iVrchol > 0 && iVrchol < t.length - 1, `vrchol v okně ${iVrchol + 1}/${t.length}`);
  kontrola("na konci zase tmavne", konec < vrchol * 0.8, `${konec} Hz`);
  kontrola("nezačíná ani nekončí lupnutím",
    r.profil[0].hlasitost < r.profil[3].hlasitost && r.profil[8].hlasitost < r.profil[4].hlasitost);
  kontrola("není to jen jeden tón", vrchol - Math.min(...t) > 250, `rozsah ${Math.min(...t)}–${vrchol} Hz`);

  console.log(chyby ? `\n✗ ${chyby} problém(ů)\n` : "\n✓ zní to jako mňau\n");
  app.exit(chyby ? 1 : 0);
});
