"use strict";
/**
 * Most mezi aplikací a hrou.
 *
 * Hra samotná (game/index.html) o Electronu nic neví a nemusí — vše, co
 * aplikace potřebuje ukázat (oznámení o aktualizaci), si preload vykreslí
 * sám do DOMu. Herní soubor tak zůstává obyčejné HTML, které jde pořád
 * otevřít i dvojklikem v prohlížeči.
 */

const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("mnau", {
  info: () => ipcRenderer.invoke("mnau:info"),
  restart: () => ipcRenderer.invoke("mnau:restart"),
  checkUpdates: () => ipcRenderer.invoke("mnau:check-updates")
});

/* ------------------------------------------------------------ bublina */

const CSS = `
#mnau-toast {
  position: fixed; right: 18px; bottom: 18px; z-index: 99999;
  max-width: 330px; padding: 14px 16px;
  font: 14px/1.45 "Trebuchet MS", system-ui, sans-serif; color: #fff;
  background: rgba(32, 23, 52, .95);
  border: 1px solid rgba(255,255,255,.18); border-radius: 14px;
  box-shadow: 0 12px 34px rgba(0,0,0,.45);
  transform: translateY(140%); opacity: 0;
  transition: transform .45s cubic-bezier(.2,.9,.3,1.2), opacity .35s;
}
#mnau-toast.on { transform: translateY(0); opacity: 1; }
#mnau-toast .t { font-weight: bold; margin-bottom: 3px; }
#mnau-toast .s { color: rgba(255,255,255,.72); font-size: 12.5px; }
#mnau-toast .row { margin-top: 11px; display: flex; gap: 8px; }
#mnau-toast button {
  font: bold 13px "Trebuchet MS", system-ui, sans-serif; cursor: pointer;
  padding: 7px 13px; border-radius: 9px; border: 0; color: #2b2140;
  background: #ffe98a;
}
#mnau-toast button.ghost { background: rgba(255,255,255,.13); color: #fff; }
#mnau-toast button:hover { filter: brightness(1.08); }
`;

function ensureToast() {
  let el = document.getElementById("mnau-toast");
  if (el) return el;
  const style = document.createElement("style");
  style.textContent = CSS;
  document.head.appendChild(style);
  el = document.createElement("div");
  el.id = "mnau-toast";
  document.body.appendChild(el);
  return el;
}

function showToast({ title, sub, actions }) {
  const el = ensureToast();
  el.innerHTML = "";

  const t = document.createElement("div");
  t.className = "t"; t.textContent = title;
  el.appendChild(t);

  if (sub) {
    const s = document.createElement("div");
    s.className = "s"; s.textContent = sub;
    el.appendChild(s);
  }

  const row = document.createElement("div");
  row.className = "row";
  for (const a of actions) {
    const b = document.createElement("button");
    b.textContent = a.label;
    if (a.ghost) b.className = "ghost";
    b.addEventListener("click", () => { hideToast(); a.run && a.run(); });
    row.appendChild(b);
  }
  el.appendChild(row);

  requestAnimationFrame(() => el.classList.add("on"));
}

function hideToast() {
  const el = document.getElementById("mnau-toast");
  if (el) el.classList.remove("on");
}

/* ------------------------------------------------------------- napojení */

const queue = [];
let ready = false;

ipcRenderer.on("mnau:update", (_e, payload) => {
  if (!ready) { queue.push(payload); return; }
  render(payload);
});

function render(p) {
  if (p.kind === "game-ready") {
    showToast({
      title: p.text,
      sub: "Stáhla se na pozadí. Projeví se po restartu hry — o postup nepřijdeš, ukládá se do prohlížeče.",
      actions: [
        { label: "Restartovat teď", run: () => ipcRenderer.invoke("mnau:restart") },
        { label: "Až příště", ghost: true }
      ]
    });
  } else if (p.kind === "app-update") {
    showToast({
      title: p.text,
      sub: "Tahle aktualizace mění samotnou aplikaci, takže se musí stáhnout ručně.",
      actions: [
        { label: "Otevřít stažení", run: () => ipcRenderer.invoke("mnau:open-external", p.url) },
        { label: "Zavřít", ghost: true }
      ]
    });
  }
}

window.addEventListener("DOMContentLoaded", () => {
  ready = true;
  while (queue.length) render(queue.shift());
});
