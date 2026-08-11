"use strict";
/**
 * Vykreslí ikonu aplikace (1024×1024 PNG) do build/icon.png.
 * Spouští se přes Electron, protože potřebuje canvas:  npm run icon
 */

const { app, BrowserWindow } = require("electron");
const fs = require("node:fs");
const path = require("node:path");

const OUT = path.join(__dirname, "..", "build", "icon.png");

const HTML = `<!doctype html><meta charset="utf-8"><body style="margin:0">
<canvas id="c" width="1024" height="1024"></canvas>
<script>
const g = document.getElementById('c').getContext('2d');
const S = 1024;

function roundRect(x,y,w,h,r){
  g.beginPath(); g.moveTo(x+r,y);
  g.arcTo(x+w,y,x+w,y+h,r); g.arcTo(x+w,y+h,x,y+h,r);
  g.arcTo(x,y+h,x,y,r);     g.arcTo(x,y,x+w,y,r); g.closePath();
}
function heart(x,y,s){
  g.beginPath();
  g.moveTo(x, y+s*0.32);
  g.bezierCurveTo(x, y-s*0.05, x-s*0.52, y-s*0.05, x-s*0.52, y+s*0.36);
  g.bezierCurveTo(x-s*0.52, y+s*0.72, x-s*0.08, y+s*0.92, x, y+s*1.12);
  g.bezierCurveTo(x+s*0.08, y+s*0.92, x+s*0.52, y+s*0.72, x+s*0.52, y+s*0.36);
  g.bezierCurveTo(x+s*0.52, y-s*0.05, x, y-s*0.05, x, y+s*0.32);
  g.closePath();
}

/* pozadí — jemný přechod obloha → růžová, v macOS zaoblenÃ©m čtverci */
const bg = g.createLinearGradient(0,0,0,S);
bg.addColorStop(0,'#8fd8ff'); bg.addColorStop(0.55,'#cfeaff'); bg.addColorStop(1,'#ffd9e6');
roundRect(0,0,S,S,225); g.fillStyle = bg; g.fill();

/* travička dole */
g.save(); roundRect(0,0,S,S,225); g.clip();
g.fillStyle = '#8ad46a'; g.beginPath();
g.moveTo(-20,S); g.lineTo(-20,825);
for(let x=-20;x<=S+20;x+=40) g.quadraticCurveTo(x+20,795,x+40,825);
g.lineTo(S+20,S); g.closePath(); g.fill();
g.fillStyle = '#7ec850'; g.fillRect(-20,825,S+40,26);
g.restore();

/* srdíčka v pozadí */
g.fillStyle = 'rgba(255,140,175,.30)';
heart(180,215,150); g.fill();
heart(858,300,110); g.fill();

/* ---- kočičí hlava ---- */
const cx = 512, cy = 530, R = 248;
const fur = '#f2a25c', dark = '#d9813c', belly = '#ffe6cd';

g.save(); g.translate(cx, cy);

/* stín */
g.fillStyle = 'rgba(60,40,70,.16)';
g.beginPath(); g.ellipse(0, R*1.08, R*0.90, R*0.15, 0, 0, 7); g.fill();

/* uši */
g.fillStyle = fur;
g.beginPath(); g.moveTo(-R*0.86,-R*0.36); g.lineTo(-R*1.02,-R*1.30); g.lineTo(-R*0.14,-R*0.78); g.closePath(); g.fill();
g.beginPath(); g.moveTo( R*0.86,-R*0.36); g.lineTo( R*1.02,-R*1.30); g.lineTo( R*0.14,-R*0.78); g.closePath(); g.fill();
g.fillStyle = '#ffb3c6';
g.beginPath(); g.moveTo(-R*0.76,-R*0.48); g.lineTo(-R*0.88,-R*1.10); g.lineTo(-R*0.30,-R*0.76); g.closePath(); g.fill();
g.beginPath(); g.moveTo( R*0.76,-R*0.48); g.lineTo( R*0.88,-R*1.10); g.lineTo( R*0.30,-R*0.76); g.closePath(); g.fill();

/* lebka */
g.fillStyle = fur;
g.beginPath(); g.ellipse(0,0,R,R*0.90,0,0,7); g.fill();

/* pruhy */
g.strokeStyle = dark; g.lineWidth = R*0.10; g.lineCap = 'round';
g.beginPath(); g.moveTo(-R*0.17,-R*0.80); g.lineTo(-R*0.22,-R*0.48); g.stroke();
g.beginPath(); g.moveTo( R*0.10,-R*0.83); g.lineTo( R*0.10,-R*0.51); g.stroke();
g.beginPath(); g.moveTo(-R*0.52,-R*0.62); g.lineTo(-R*0.62,-R*0.40); g.stroke();
g.beginPath(); g.moveTo( R*0.46,-R*0.66); g.lineTo( R*0.56,-R*0.44); g.stroke();

/* tlamička */
g.fillStyle = belly;
g.beginPath(); g.ellipse(0, R*0.30, R*0.60, R*0.42, 0, 0, 7); g.fill();

/* oči */
g.fillStyle = '#2c2438';
g.beginPath(); g.ellipse(-R*0.36, R*0.00, R*0.135, R*0.175, 0, 0, 7); g.fill();
g.beginPath(); g.ellipse( R*0.36, R*0.00, R*0.135, R*0.175, 0, 0, 7); g.fill();
g.fillStyle = '#fff';
g.beginPath(); g.arc(-R*0.30,-R*0.07, R*0.055, 0, 7); g.fill();
g.beginPath(); g.arc( R*0.42,-R*0.07, R*0.055, 0, 7); g.fill();

/* nosík a pusa */
g.fillStyle = '#ff8fa8';
g.beginPath(); g.moveTo(-R*0.085, R*0.20); g.lineTo(R*0.085, R*0.20); g.lineTo(0, R*0.32); g.closePath(); g.fill();
g.strokeStyle = '#4a3d58'; g.lineWidth = R*0.035; g.lineCap = 'round';
g.beginPath();
g.moveTo(0, R*0.33); g.quadraticCurveTo(-R*0.13, R*0.47, -R*0.24, R*0.35);
g.moveTo(0, R*0.33); g.quadraticCurveTo( R*0.13, R*0.47,  R*0.24, R*0.35);
g.stroke();

/* tvářičky */
g.fillStyle = 'rgba(255,130,165,.42)';
g.beginPath(); g.ellipse(-R*0.62, R*0.26, R*0.16, R*0.10, 0, 0, 7); g.fill();
g.beginPath(); g.ellipse( R*0.62, R*0.26, R*0.16, R*0.10, 0, 0, 7); g.fill();

/* vousky */
g.strokeStyle = 'rgba(70,58,88,.55)'; g.lineWidth = R*0.026;
g.beginPath();
g.moveTo(-R*0.55, R*0.22); g.lineTo(-R*1.30, R*0.08);
g.moveTo(-R*0.55, R*0.34); g.lineTo(-R*1.28, R*0.46);
g.moveTo( R*0.55, R*0.22); g.lineTo( R*1.30, R*0.08);
g.moveTo( R*0.55, R*0.34); g.lineTo( R*1.28, R*0.46);
g.stroke();
g.restore();

/* srdíčko u ouška */
g.fillStyle = '#ff5f8d';
heart(792, 214, 132); g.fill();
g.fillStyle = 'rgba(255,255,255,.55)';
g.beginPath(); g.ellipse(770, 250, 16, 22, -0.4, 0, 7); g.fill();

window.__png = document.getElementById('c').toDataURL('image/png');
</script></body>`;

app.whenReady().then(async () => {
  const win = new BrowserWindow({ show: false, width: 1100, height: 1100, webPreferences: { offscreen: true } });
  await win.loadURL("data:text/html;charset=utf-8," + encodeURIComponent(HTML));
  const dataUrl = await win.webContents.executeJavaScript("window.__png");
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, Buffer.from(dataUrl.split(",")[1], "base64"));
  const kb = (fs.statSync(OUT).size / 1024).toFixed(1);
  console.log(`✓ ${path.relative(process.cwd(), OUT)} — 1024×1024, ${kb} kB`);
  app.exit(0);
});
