"use strict";
/**
 * Ostrý test aktualizací:  npm run test:live
 *
 * Na rozdíl od `npm test` tenhle nic nepodvrhuje — sáhne si na skutečný
 * manifest na GitHubu, stáhne skutečnou hru a ověří kontrolní součet.
 * Odpovídá na otázku "dorazí aktualizace až k přítelkyni na počítač?".
 *
 * Aby bylo co stahovat, na dobu testu dočasně sníží verzi v game/version.json
 * a pak ji zase vrátí zpět.
 */

const { app } = require("electron");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const crypto = require("node:crypto");

const sandbox = fs.mkdtempSync(path.join(os.tmpdir(), "mnau-live-"));
app.setPath("userData", sandbox);

const { checkForUpdates, resolveActiveGameDir } = require("../src/updater");
const cfg = require("../package.json").mnau;

const VERSION_FILE = path.join(__dirname, "..", "game", "version.json");
const puvodni = fs.readFileSync(VERSION_FILE, "utf8");

let chyby = 0;
const ok = (jmeno, cond, detail) => {
  if (cond) console.log("  ✓ " + jmeno);
  else { chyby++; console.log("  ✗ " + jmeno + (detail ? "\n      " + detail : "")); }
};

app.whenReady().then(async () => {
  console.log("\nOstrá aktualizace z GitHubu\n");
  const skutecnaVerze = JSON.parse(puvodni).version;

  try {
    // --- 1. manifest je vůbec dostupný a odpovídá tomu, co je v repozitáři
    console.log(" manifest na GitHubu");
    const res = await fetch(cfg.manifestUrl + "?t=" + Date.now(), { headers: { "Cache-Control": "no-cache" } });
    ok("manifest jde stáhnout", res.ok, "HTTP " + res.status);
    if (!res.ok) throw new Error("bez manifestu nemá smysl pokračovat");
    const manifest = await res.json();
    console.log("      hra " + manifest.gameVersion + ", aplikace " + manifest.appVersion +
                ", souborů " + (manifest.files || []).length);
    ok("manifest sedí s verzí v repozitáři", manifest.gameVersion === skutecnaVerze,
       "manifest má " + manifest.gameVersion + ", game/version.json má " + skutecnaVerze +
       " — chybí spustit `npm run release:game` a pushnout?");

    // --- 2. kontrolní součty odpovídají souborům, které na GitHubu opravdu leží
    console.log("\n kontrolní součty");
    for (const f of manifest.files || []) {
      const r = await fetch(f.url + "?t=" + Date.now());
      if (!r.ok) { ok(f.path + " je ke stažení", false, "HTTP " + r.status); continue; }
      const buf = Buffer.from(await r.arrayBuffer());
      const got = crypto.createHash("sha256").update(buf).digest("hex");
      ok(f.path + " má souhlasící kontrolní součet", got === f.sha256,
         "na GitHubu " + got.slice(0, 12) + "…, v manifestu " + String(f.sha256).slice(0, 12) + "…");
    }

    // --- 3. celý průchod: tvářím se jako stará instalace a nechám ji aktualizovat
    console.log("\n stará instalace se aktualizuje");
    fs.writeFileSync(VERSION_FILE, JSON.stringify({ version: "0.0.1" }, null, 2) + "\n");
    const r = await checkForUpdates();
    ok("aktualizace se stáhla", r.state === "ready", "stav: " + r.state + " " + (r.message || ""));
    ok("stáhla se ta správná verze", r.gameVersion === manifest.gameVersion, "dostal " + r.gameVersion);

    const aktivni = resolveActiveGameDir();
    ok("po restartu by se hrála nová verze", aktivni.version === manifest.gameVersion);
    const html = fs.existsSync(path.join(aktivni.dir, "index.html"))
      ? fs.readFileSync(path.join(aktivni.dir, "index.html"), "utf8") : "";
    ok("stažená hra je kompletní", html.includes("<canvas") && html.includes("</html>"),
       "délka " + html.length + " znaků");
    ok("stažená hra je opravdu ta z GitHubu",
       crypto.createHash("sha256").update(html).digest("hex") ===
       (manifest.files.find(f => f.path === "index.html") || {}).sha256);
  } catch (err) {
    chyby++;
    console.log("  ✗ test spadl: " + (err && err.message));
  } finally {
    fs.writeFileSync(VERSION_FILE, puvodni);            // vrátit verzi zpět
    fs.rmSync(sandbox, { recursive: true, force: true });
  }

  console.log(`\n${chyby ? "✗" : "✓"} ${chyby ? chyby + " problém(ů)" : "aktualizace funguje od GitHubu až po disk"}\n`);
  app.exit(chyby ? 1 : 0);
});
