"use strict";

const { app, BrowserWindow, Menu, shell, ipcMain, dialog } = require("electron");
const path = require("node:path");

/* Pozor na diakritiku:
   macOS spadne (SIGTRAP) hned při startu, když má spustitelný soubor v názvu
   háček — proto se aplikace jmenuje "Mnau.app" a hezký název "Mňau!" je jen
   v Info.plist (CFBundleName / CFBundleDisplayName).
   Ze stejného důvodu si držíme i složku s daty bez diakritiky a explicitně —
   musí to být dřív, než se načte updater, který si cestu čte při require. */
app.setPath("userData", path.join(app.getPath("appData"), "Mnau"));

const { checkForUpdates, resolveActiveGameDir } = require("./updater");

const cfg = require("../package.json").mnau;
const NAZEV = "Mňau!";

let win = null;
let activeGame = null;
let pendingUpdate = null;      // {gameVersion} — čeká na restart
let checking = false;

/* --------------------------------------------------------------- okno */

function createWindow() {
  activeGame = resolveActiveGameDir();

  win = new BrowserWindow({
    width: 1120,
    height: 700,
    minWidth: 640,
    minHeight: 400,
    backgroundColor: "#1d1730",
    title: NAZEV,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      backgroundThrottling: false        // hra nesmí usnout, když okno není vpředu
    }
  });

  win.loadFile(path.join(activeGame.dir, "index.html"));
  win.once("ready-to-show", () => win.show());

  // vývojová pomůcka: MNAU_SCREENSHOT=/cesta/obrazek.png npm start
  if (process.env.MNAU_SCREENSHOT) {
    win.webContents.once("did-finish-load", () => {
      setTimeout(async () => {
        if (process.env.MNAU_SCREENSHOT_JS) {
          await win.webContents.executeJavaScript(process.env.MNAU_SCREENSHOT_JS);
          await new Promise(r => setTimeout(r, 400));
        }
        const img = await win.webContents.capturePage();
        require("node:fs").writeFileSync(process.env.MNAU_SCREENSHOT, img.toPNG());
        console.log("snímek uložen:", process.env.MNAU_SCREENSHOT);
        app.exit(0);
      }, Number(process.env.MNAU_SCREENSHOT_DELAY || 2500));
    });
  }
  win.on("closed", () => { win = null; });

  // hra je čistě lokální — ven se smí jen přes prohlížeč a jen po HTTPS
  win.webContents.setWindowOpenHandler(({ url }) => { openExternal(url); return { action: "deny" }; });
  win.webContents.on("will-navigate", (e, url) => {
    if (url !== win.webContents.getURL()) { e.preventDefault(); openExternal(url); }
  });
}

function openExternal(url) {
  try {
    if (new URL(url).protocol === "https:") shell.openExternal(url);
  } catch { /* neplatná adresa — ignorujeme */ }
}

/* ------------------------------------------------------------ aktualizace */

function notifyRenderer(payload) {
  if (win && !win.isDestroyed()) win.webContents.send("mnau:update", payload);
}

async function runUpdateCheck({ silent }) {
  if (checking) return;
  checking = true;
  try {
    const res = await checkForUpdates();

    if (res.state === "ready") {
      pendingUpdate = { gameVersion: res.gameVersion };
      notifyRenderer({
        kind: "game-ready",
        version: res.gameVersion,
        text: "Je tu nová verze hry " + res.gameVersion + " 🎉"
      });
    } else if (res.appUpdate) {
      notifyRenderer({
        kind: "app-update",
        version: res.appUpdate.version,
        url: res.appUpdate.url,
        text: "Nová verze aplikace " + res.appUpdate.version
      });
    } else if (!silent) {
      const zprava = {
        "up-to-date": "Máš nejnovější verzi hry (" + res.gameVersion + ").",
        "offline":    "Nepodařilo se spojit se serverem.\n\n" + (res.message || ""),
        "error":      "Aktualizaci se nepodařilo stáhnout.\n\n" + (res.message || "")
      }[res.state] || "Hotovo.";
      dialog.showMessageBox(win, { type: res.state === "up-to-date" ? "info" : "warning",
        title: "Aktualizace", message: NAZEV, detail: zprava, buttons: ["OK"] });
    }
  } finally {
    checking = false;
  }
}

ipcMain.handle("mnau:restart", () => { app.relaunch(); app.exit(0); });
ipcMain.handle("mnau:check-updates", () => runUpdateCheck({ silent: false }));
ipcMain.handle("mnau:open-external", (_e, url) => openExternal(url));
ipcMain.handle("mnau:info", () => ({
  appVersion: app.getVersion(),
  gameVersion: activeGame ? activeGame.version : "?",
  pending: pendingUpdate ? pendingUpdate.gameVersion : null
}));

/* ---------------------------------------------------------------- menu */

function buildMenu() {
  const template = [
    {
      label: NAZEV,
      submenu: [
        { role: "about", label: "O aplikaci " + NAZEV },
        { type: "separator" },
        { label: "Zkontrolovat aktualizace…", click: () => runUpdateCheck({ silent: false }) },
        { type: "separator" },
        { role: "hide", label: "Skrýt " + NAZEV },
        { role: "hideOthers", label: "Skrýt ostatní" },
        { role: "unhide", label: "Zobrazit vše" },
        { type: "separator" },
        { role: "quit", label: "Ukončit " + NAZEV }
      ]
    },
    {
      label: "Hra",
      submenu: [
        {
          label: "Hrát znovu od začátku",
          accelerator: "CmdOrCtrl+R",
          click: () => win && win.webContents.reload()
        },
        { type: "separator" },
        { role: "togglefullscreen", label: "Celá obrazovka" },
        { type: "separator" },
        {
          label: "Otevřít stránku hry na GitHubu",
          click: () => openExternal(cfg.releasesUrl)
        }
      ]
    },
    {
      label: "Okno",
      submenu: [
        { role: "minimize", label: "Minimalizovat" },
        { role: "zoom", label: "Zvětšit" },
        { type: "separator" },
        { role: "front", label: "Přenést vše dopředu" }
      ]
    }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

/* ---------------------------------------------------------------- start */

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (win) { if (win.isMinimized()) win.restore(); win.focus(); }
  });

  app.whenReady().then(() => {
    buildMenu();
    createWindow();

    // kontrola na pozadí chvíli po startu, ať se hra nezdržuje
    setTimeout(() => runUpdateCheck({ silent: true }), 4000);

    app.on("activate", () => {
      if (BrowserWindow.getAllWindows().length === 0) createWindow();
    });
  });

  app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
}
