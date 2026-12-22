"use strict";
/**
 * Vykreslí ikonu aplikace (1024×1024 PNG) do build/icon.png:  npm run icon
 * Kočku si půjčuje přímo ze hry, takže ikona vždycky odpovídá jejímu modelu.
 */
const { app, BrowserWindow } = require("electron");
const fs = require("node:fs"), path = require("node:path"), os = require("node:os");
app.setPath("userData", fs.mkdtempSync(path.join(os.tmpdir(), "mnau-ikona-")));

const KOD = String.raw`(() => {
  requestAnimationFrame = () => 0;
  return platno(1024, 1024, 1, () => {
    // čtverec s okrajem a zaoblením podle zvyklostí macOS
    g.save(); g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 26; g.shadowOffsetY = 12;
    g.fillStyle = "#7cc8f5"; roundRect(100, 100, 824, 824, 186); g.fill(); g.restore();
    g.save(); roundRect(100, 100, 824, 824, 186); g.clip();
    g.save(); g.translate(100, 100); g.scale(1.62, 1.62); drawBackground({ x:300, y:0 }, "day", 1); g.restore();
    zare(512, 470, 430, "255,250,215", .75);
    g.save(); g.translate(100, 838); g.scale(3.2, 3.2);
    g.fillStyle = vzor("day", false); g.fillRect(-10, 0, 300, 60);
    kresliPovrch({ pod:false, body:[[-20,0],[290,0]] }, "day"); g.restore();
    g.save(); g.translate(492, 850); g.scale(11.6, 11.6);
    drawCat(0, 0, 1, { t:.35, kabat:0, sed:1 }); g.restore();
    g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 8; roundRect(104, 104, 816, 816, 182); g.stroke();
    g.restore();
  }).toDataURL("image/png");
})()`;

app.whenReady().then(async () => {
  const w = new BrowserWindow({ show: false });
  await w.loadFile(path.join(__dirname, "..", "game", "index.html"));
  const url = await w.webContents.executeJavaScript(KOD);
  const cil = path.join(__dirname, "..", "build", "icon.png");
  fs.writeFileSync(cil, Buffer.from(url.split(",")[1], "base64"));
  console.log("✓ build/icon.png");
  app.exit(0);
});
