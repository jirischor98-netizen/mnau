"use strict";
/**
 * Testy aktualizačního mechanismu:  npm test
 *
 * Běží pod Electronem (updater potřebuje app.getPath), síť je podvržená,
 * takže test nic nestahuje a nezávisí na GitHubu.
 */

const { app } = require("electron");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const crypto = require("node:crypto");

const sandbox = fs.mkdtempSync(path.join(os.tmpdir(), "mnau-test-"));
app.setPath("userData", sandbox);          // musí být PŘED require updateru

const { checkForUpdates, resolveActiveGameDir, cmpVersions, USER_GAME_ROOT } = require("../src/updater");
const cfg = require("../package.json").mnau;

let passed = 0, failed = 0;
function ok(name, cond, detail) {
  if (cond) { passed++; console.log("  ✓ " + name); }
  else { failed++; console.log("  ✗ " + name + (detail ? "\n      " + detail : "")); }
}
function eq(name, got, want) { ok(name, got === want, `dostal ${JSON.stringify(got)}, čekal ${JSON.stringify(want)}`); }

const sha = s => crypto.createHash("sha256").update(s).digest("hex");
/** verze hry zabalená v aplikaci — testy se k ní musí umět vrátit */
const ZABALENA = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "game", "version.json"), "utf8")
).version;
const GAME = "<html><body><canvas id=c></canvas><script>1</script></body></html>";
const url = f => cfg.allowedFilePrefix + "main/game/" + f;

/** Podvrhne síť: manifest + soubory podle zadané mapy. */
function mockNet(manifest, files) {
  global.fetch = async (u) => {
    const clean = String(u).split("?")[0];
    if (clean === cfg.manifestUrl) {
      return { ok: true, status: 200, json: async () => manifest };
    }
    if (files && files[clean] !== undefined) {
      const body = files[clean];
      return { ok: true, status: 200, arrayBuffer: async () => new TextEncoder().encode(body).buffer };
    }
    return { ok: false, status: 404, json: async () => ({}), arrayBuffer: async () => new ArrayBuffer(0) };
  };
}

function resetState() {
  fs.rmSync(USER_GAME_ROOT, { recursive: true, force: true });
}

app.whenReady().then(async () => {
  console.log("\nAktualizace hry\n");

  /* ---------------------------------------------------------- verze */
  console.log(" porovnávání verzí");
  ok("1.2.0 > 1.1.9", cmpVersions("1.2.0", "1.1.9") > 0);
  ok("1.10.0 > 1.9.0 (ne textově!)", cmpVersions("1.10.0", "1.9.0") > 0);
  ok("2.0.0 > 1.99.99", cmpVersions("2.0.0", "1.99.99") > 0);
  ok("1.0.0 == 1.0.0", cmpVersions("1.0.0", "1.0.0") === 0);
  ok("nesmysl se nerozbije", cmpVersions(undefined, "1.0.0") < 0);

  /* -------------------------------------------------- výchozí stav */
  console.log("\n bez stažené verze");
  resetState();
  const a0 = resolveActiveGameDir();
  eq("hraje se verze zabalená v aplikaci", a0.version, ZABALENA);
  ok("ukazuje na složku game/ v aplikaci", a0.dir.endsWith(path.join("", "game")) || a0.dir.includes("game"));

  /* ------------------------------------------------------ offline */
  console.log("\n bez internetu");
  global.fetch = async () => { throw new Error("network down"); };
  eq("offline nespadne, jen se nic nestane", (await checkForUpdates()).state, "offline");

  /* ------------------------------------------- stejná / starší verze */
  console.log("\n žádná novinka");
  mockNet({ gameVersion: ZABALENA, appVersion: "1.0.0", files: [] });
  eq("stejná verze = up-to-date", (await checkForUpdates()).state, "up-to-date");
  mockNet({ gameVersion: "0.5.0", appVersion: "1.0.0", files: [] });
  eq("starší verze se ignoruje", (await checkForUpdates()).state, "up-to-date");

  /* -------------------------------------------------- šťastná cesta */
  console.log("\n nová verze hry");
  resetState();
  mockNet(
    { gameVersion: "9.9.9", appVersion: "1.0.0",
      files: [{ path: "index.html", url: url("index.html"), sha256: sha(GAME) }] },
    { [url("index.html")]: GAME }
  );
  const r1 = await checkForUpdates();
  eq("stav po stažení", r1.state, "ready");
  eq("nová verze", r1.gameVersion, "9.9.9");
  const a1 = resolveActiveGameDir();
  eq("po restartu se hraje nová", a1.version, "9.9.9");
  ok("soubor je opravdu na disku", fs.existsSync(path.join(a1.dir, "index.html")));
  eq("a má správný obsah", fs.readFileSync(path.join(a1.dir, "index.html"), "utf8"), GAME);

  /* ------------------------------------------------ poškozený soubor */
  console.log("\n obrana proti poškozenému stažení");
  resetState();
  mockNet(
    { gameVersion: "9.9.9", files: [{ path: "index.html", url: url("index.html"), sha256: sha("něco jiného") }] },
    { [url("index.html")]: GAME }
  );
  const r2 = await checkForUpdates();
  eq("nesedící kontrolní součet = chyba", r2.state, "error");
  ok("chyba zmiňuje kontrolní součet", /součet/.test(r2.message || ""), r2.message);
  eq("hraje se dál stará verze", resolveActiveGameDir().version, ZABALENA);

  /* ------------------------------------------------- uříznutý soubor */
  console.log("\n obrana proti nekompletní hře");
  resetState();
  const zmrzacene = "<html><body>tohle není hra</body>";
  mockNet(
    { gameVersion: "9.9.9", files: [{ path: "index.html", url: url("index.html"), sha256: sha(zmrzacene) }] },
    { [url("index.html")]: zmrzacene }
  );
  eq("soubor bez canvasu se odmítne", (await checkForUpdates()).state, "error");
  eq("a zůstane stará verze", resolveActiveGameDir().version, ZABALENA);

  /* --------------------------------------------------- cizí server */
  console.log("\n obrana proti cizímu zdroji");
  resetState();
  mockNet(
    { gameVersion: "9.9.9", files: [{ path: "index.html", url: "https://zlyweb.example/hra.html", sha256: sha(GAME) }] },
    { "https://zlyweb.example/hra.html": GAME }
  );
  const r3 = await checkForUpdates();
  eq("soubor mimo náš GitHub se nestáhne", r3.state, "error");
  ok("chyba to říká", /mimo povolený zdroj/.test(r3.message || ""), r3.message);

  /* ------------------------------------------------ únik ze složky */
  console.log("\n obrana proti úniku ze složky");
  resetState();
  mockNet(
    { gameVersion: "9.9.9", files: [{ path: "../../../../evil.txt", url: url("x"), sha256: sha(GAME) }] },
    { [url("x")]: GAME }
  );
  const r4 = await checkForUpdates();
  eq("cesta s .. se odmítne", r4.state, "error");
  ok("nic se nezapsalo mimo sandbox", !fs.existsSync(path.join(sandbox, "..", "..", "..", "..", "evil.txt")));

  /* ------------------------------------------- aktualizace aplikace */
  console.log("\n nová verze aplikace");
  resetState();
  mockNet({ gameVersion: ZABALENA, appVersion: "99.0.0", appDownloadUrl: cfg.releasesUrl, files: [] });
  const r5 = await checkForUpdates();
  eq("ohlásí se app-update", r5.state, "app-update");
  eq("s odkazem na Releases", r5.appUpdate.url, cfg.releasesUrl);

  /* ------------------------------------------------------- úklid */
  console.log("\n úklid starých verzí");
  resetState();
  for (const v of ["2.0.0", "3.0.0", "4.0.0"]) {
    for (let i = 0; i < 1; i++) {
      const d = path.join(USER_GAME_ROOT, v);
      fs.mkdirSync(d, { recursive: true });
      fs.writeFileSync(path.join(d, "index.html"), GAME);
    }
  }
  mockNet(
    { gameVersion: "5.0.0", files: [{ path: "index.html", url: url("index.html"), sha256: sha(GAME) }] },
    { [url("index.html")]: GAME }
  );
  await checkForUpdates();
  await new Promise(r => setTimeout(r, 300));
  const zbylo = fs.readdirSync(USER_GAME_ROOT).filter(n => /^\d/.test(n)).sort();
  ok("staré verze se smazaly, nejnovější zůstaly", zbylo.length <= 2, "zbylo: " + zbylo.join(", "));

  fs.rmSync(sandbox, { recursive: true, force: true });
  console.log(`\n${failed ? "✗" : "✓"} ${passed} prošlo, ${failed} selhalo\n`);
  app.exit(failed ? 1 : 0);
});
