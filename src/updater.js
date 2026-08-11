"use strict";
/**
 * Aktualizace OBSAHU hry (ne binárky aplikace).
 *
 * Proč takhle: tichá výměna .app na macOS vyžaduje podpis od Apple (99 $/rok).
 * Hra je ale jen HTML + JS, takže místo aplikace aktualizujeme její obsah —
 * ten se stáhne do userData a příště se spustí novější verze. Žádný podpis,
 * žádný instalátor, žádný Gatekeeper.
 *
 * Bezpečnost:
 *  - manifest i soubory se stahují jen z HTTPS adresy pevně dané v package.json,
 *  - u každého souboru se ověřuje SHA-256 z manifestu,
 *  - nová verze se aktivuje až když je celá stažená a ověřená (atomicky).
 */

const { app } = require("electron");
const path = require("node:path");
const fs = require("node:fs");
const fsp = require("node:fs/promises");
const crypto = require("node:crypto");

const cfg = require("../package.json").mnau;

const BUNDLED_GAME_DIR = path.join(__dirname, "..", "game");
const USER_GAME_ROOT = path.join(app.getPath("userData"), "game");
const STATE_FILE = path.join(USER_GAME_ROOT, "state.json");

const FETCH_TIMEOUT_MS = 12000;
const MAX_FILE_BYTES = 25 * 1024 * 1024;   // strop, ať nás manifest nepřinutí stáhnout cokoliv
const KEEP_VERSIONS = 2;

/* ------------------------------------------------------------------ pomůcky */

/** Porovná verze typu "1.2.3". Vrací >0 když a > b. */
function cmpVersions(a, b) {
  const pa = String(a || "0").split(".").map(n => parseInt(n, 10) || 0);
  const pb = String(b || "0").split(".").map(n => parseInt(n, 10) || 0);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
    const d = (pa[i] || 0) - (pb[i] || 0);
    if (d) return d;
  }
  return 0;
}

function readJsonSync(file, fallback) {
  try { return JSON.parse(fs.readFileSync(file, "utf8")); }
  catch { return fallback; }
}

function sha256(buf) {
  return crypto.createHash("sha256").update(buf).digest("hex");
}

async function fetchWithTimeout(url, opts = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT_MS);
  try {
    return await fetch(url, { ...opts, signal: ctrl.signal, redirect: "follow" });
  } finally {
    clearTimeout(timer);
  }
}

/** Hra musí vypadat jako hra — pojistka proti prázdnému/uříznutému souboru. */
function looksLikeGame(html) {
  return html.includes("<canvas") && html.includes("</html>");
}

/* --------------------------------------------------- která verze se má hrát */

function bundledVersion() {
  return readJsonSync(path.join(BUNDLED_GAME_DIR, "version.json"), { version: "0.0.0" }).version;
}

/**
 * Vrátí složku s nejnovější použitelnou verzí hry: buď staženou z internetu,
 * nebo tu zabalenou v aplikaci.
 */
function resolveActiveGameDir() {
  const bundled = { version: bundledVersion(), dir: BUNDLED_GAME_DIR };
  const state = readJsonSync(STATE_FILE, null);
  if (!state || !state.version || !state.dir) return bundled;

  const indexFile = path.join(state.dir, "index.html");
  if (!fs.existsSync(indexFile)) return bundled;
  if (cmpVersions(state.version, bundled.version) <= 0) return bundled;   // aplikace mezitím přeskočila stažené

  return { version: state.version, dir: state.dir };
}

/* ------------------------------------------------------------- stahování */

async function downloadVerified(url, expectedSha) {
  if (!url.startsWith(cfg.allowedFilePrefix)) {
    throw new Error("soubor mimo povolený zdroj: " + url);
  }
  const res = await fetchWithTimeout(url);
  if (!res.ok) throw new Error("HTTP " + res.status + " u " + url);

  const buf = Buffer.from(await res.arrayBuffer());
  if (buf.length > MAX_FILE_BYTES) throw new Error("soubor je příliš velký");

  const got = sha256(buf);
  if (got !== String(expectedSha).toLowerCase()) {
    // typicky když CDN ještě servíruje starý soubor — zkusíme to příště znovu
    throw new Error("nesouhlasí kontrolní součet (" + got.slice(0, 12) + "…)");
  }
  return buf;
}

async function cleanupOldVersions(keepDir) {
  try {
    const entries = await fsp.readdir(USER_GAME_ROOT, { withFileTypes: true });
    const dirs = entries
      .filter(e => e.isDirectory() && /^\d+\.\d+\.\d+$/.test(e.name))
      .map(e => e.name)
      .sort(cmpVersions)
      .reverse();
    for (const name of dirs.slice(KEEP_VERSIONS)) {
      const dir = path.join(USER_GAME_ROOT, name);
      if (dir !== keepDir) await fsp.rm(dir, { recursive: true, force: true });
    }
    // zbytky po přerušeném stahování
    for (const e of entries) {
      if (e.isDirectory() && e.name.startsWith(".tmp-")) {
        await fsp.rm(path.join(USER_GAME_ROOT, e.name), { recursive: true, force: true });
      }
    }
  } catch { /* úklid je nepovinný */ }
}

/* ------------------------------------------------------------- hlavní běh */

/**
 * Zkontroluje aktualizace. Nikdy nevyhodí výjimku — vrací popis výsledku.
 * @returns {Promise<{state:string, [gameVersion]:string, [url]:string, [message]:string}>}
 */
async function checkForUpdates() {
  const active = resolveActiveGameDir();
  const result = { state: "up-to-date", gameVersion: active.version };

  let manifest;
  try {
    const res = await fetchWithTimeout(cfg.manifestUrl + "?t=" + Date.now(), {
      headers: { "Cache-Control": "no-cache" }
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    manifest = await res.json();
  } catch (err) {
    return { state: "offline", message: String(err.message || err), gameVersion: active.version };
  }

  // --- nová verze samotné aplikace (vzácné — vyžaduje ruční přeinstalování)
  if (manifest.appVersion && cmpVersions(manifest.appVersion, app.getVersion()) > 0) {
    result.appUpdate = {
      version: manifest.appVersion,
      url: manifest.appDownloadUrl || cfg.releasesUrl
    };
  }

  // --- nová verze obsahu hry
  const newVersion = manifest.gameVersion;
  if (!newVersion || cmpVersions(newVersion, active.version) <= 0) {
    result.state = result.appUpdate ? "app-update" : "up-to-date";
    return result;
  }
  if (!Array.isArray(manifest.files) || manifest.files.length === 0) {
    return { state: "error", message: "manifest neobsahuje žádné soubory", gameVersion: active.version };
  }

  const targetDir = path.join(USER_GAME_ROOT, newVersion);
  const tmpDir = path.join(USER_GAME_ROOT, ".tmp-" + newVersion + "-" + Date.now());

  try {
    await fsp.mkdir(tmpDir, { recursive: true });

    for (const f of manifest.files) {
      if (typeof f.path !== "string" || f.path.includes("..") || path.isAbsolute(f.path)) {
        throw new Error("nepovolená cesta v manifestu: " + f.path);
      }
      const buf = await downloadVerified(f.url, f.sha256);
      const dest = path.join(tmpDir, f.path);
      await fsp.mkdir(path.dirname(dest), { recursive: true });
      await fsp.writeFile(dest, buf);
    }

    // pojistka: stažená hra musí být spustitelná
    const html = await fsp.readFile(path.join(tmpDir, "index.html"), "utf8");
    if (!looksLikeGame(html)) throw new Error("stažený index.html nevypadá jako hra");

    await fsp.rm(targetDir, { recursive: true, force: true });
    await fsp.rename(tmpDir, targetDir);                      // aktivace je atomická
    await fsp.writeFile(STATE_FILE, JSON.stringify({ version: newVersion, dir: targetDir }, null, 2));

    cleanupOldVersions(targetDir);

    return { ...result, state: "ready", gameVersion: newVersion, previous: active.version };
  } catch (err) {
    await fsp.rm(tmpDir, { recursive: true, force: true }).catch(() => {});
    return { state: "error", message: String(err.message || err), gameVersion: active.version };
  }
}

module.exports = { checkForUpdates, resolveActiveGameDir, cmpVersions, USER_GAME_ROOT };
