"use strict";
/**
 * Projde bot všech šest úrovní?  npm run test:urovne
 * Běží doprava a skáče přes díry, trní a nepřátele — ověřuje, že každá
 * úroveň jde dohrát a že se nikde nedá zaseknout.
 */
const { app, BrowserWindow } = require("electron");
const path = require("node:path"), fs = require("node:fs"), os = require("node:os");
app.setPath("userData", fs.mkdtempSync(path.join(os.tmpdir(), "mnau-bot-")));

const BOT = String.raw`// bot: běží doprava, skáče před dírou, trním, zdí a nepřítelem; z jeskyně ho vynese pružina
window.bot=(L,seed)=>{ let q=seed;const mr=Math.random;Math.random=()=>{q=(q*16807)%2147483647;return q/2147483647};
 loadLevel(L,false);game.state=2;let st=0,lx=0,max=0,smrti=0,maxv=0,pady=[],pomalu=0;
 const zem=(x,y)=>{for(let k=-1;k<9;k++){const c=tileAt(Math.floor(x/40),Math.floor(y/40)+k);if('#=S/\\'.includes(c)&&c!==' ')return true}return false};
 for(let i=0;i<120*240&&game.state===2;i++){const x=player.x,y=player.y,v=Math.max(180,player.vx);
  let skoc=false; for(let d=14;d<v*.26+20;d+=12){const cx=Math.floor((x+d)/40),cy=Math.floor((y-8)/40),c=tileAt(cx,cy);
    if(c==='^'||(c==='#'&&!uSvahu(cx,cy))||!zem(x+d,y))skoc=true;}
  for(const e of game.lvl.ents)if(!e.dead&&(e.k==='roomba'||e.k==='bee'||e.k==='skokan')){const dx=e.x+e.w/2-x,dy=e.y+e.h/2-(y-17);if(dx>0&&dx<v*.33+20&&Math.abs(dy)<45)skoc=true;}
  keys.ArrowRight=!(pomalu>0&&player.vx>290); pomalu--;        // po pádu jde chvíli opatrně, bez rozběhu, jako člověk
  if(skoc&&player.onGround)player.buffer=P.BUFFER; else if(!player.onGround&&player.jumps===1&&player.vy>120&&(!zem(x+20,y)||tileAt(Math.floor((x+20)/40),Math.floor((y+30)/40))==='^'||tileAt(Math.floor((x+25)/40),Math.floor((y-8)/40))==='#'))player.buffer=P.BUFFER;
  keys.Space=player.vy<0||player.buffer>0; const z=game.zasahy; updatePlay(1/120); maxv=Math.max(maxv,Math.abs(player.vx));
  if(game.zasahy>z){pomalu=120*(5+3*(pady.length%4));}if(game.zasahy>z)pady.push(Math.round(player.x/40)); if(game.state===3){smrti++;game.hearts=3;game.state=2;respawn(false)}
  if(player.x>max+4){max=player.x;st=0}else if(++st>120*14)break;}
 keys.ArrowRight=keys.Space=false;Math.random=mr;const r=[game.state===4?'CIL':'ZASEK@'+Math.round(player.x/40)+','+Math.round(player.y/40),game.time.toFixed(0)+'s','ryb '+game.vLevelu+'/'+game.fishTotal,'zasahy@'+pady.join(','),'smrti '+smrti,'v '+Math.round(maxv)].join(' ');game.state=0;return r};
`;

app.whenReady().then(async () => {
  const jedna = async i => {
    const w = new BrowserWindow({ show: false, webPreferences: { backgroundThrottling: false, partition: "bot" + i } });
    await w.loadFile(path.join(__dirname, "..", "game", "index.html"));
    await w.webContents.executeJavaScript("window.requestAnimationFrame = () => 0; Snd.muted = true;" + BOT + ";0");
    const out = [];
    for (const seed of [11, 222]) out.push(await w.webContents.executeJavaScript(`bot(${i}, ${seed})`));
    return out;
  };
  const vse = await Promise.all([0, 1, 2, 3, 4, 5].map(jedna));
  let chyb = 0;
  vse.forEach((v, i) => v.forEach(r => { const ok = r.startsWith("CIL"); if (!ok) chyb++; console.log((ok ? "✓" : "✗") + ` úroveň ${i + 1}: ${r}`); }));
  app.exit(chyb ? 1 : 0);
}).catch(e => { console.error(e); app.exit(1); });
