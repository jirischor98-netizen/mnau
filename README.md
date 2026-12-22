# Mňau! 🐾

Roztomilá kočičí plošinovka jako aplikace pro macOS — s tichými aktualizacemi
přes internet.

<p align="center"><img src="build/icon.png" width="140" alt="ikona"></p>

---

## Pro hráčku (instalace na Macu)

1. Stáhnout `Mnau-*.dmg` ze stránky
   [Releases](https://github.com/jirischor98-netizen/mnau/releases/latest)
   — `arm64` pro Macy s čipem M1/M2/M3/M4, `x64` pro starší s Intelem.
2. Otevřít stažený soubor a přetáhnout **Mňau!** do složky Aplikace.
3. **Jen napoprvé:** macOS aplikaci od neznámého vývojáře nespustí.
   Po prvním pokusu jít do **Nastavení systému → Soukromí a zabezpečení**,
   sjet dolů a kliknout na **Přesto otevřít**.

Krok 3 se dělá **jednou za život**. Všechny další aktualizace hry (nové úrovně,
opravy) se stahují samy na pozadí a nic se znovu neinstaluje.

> Proč to varování? Apple chce za podepsání aplikace 99 $ ročně. Bez podpisu
> je hra úplně stejná, jen si macOS chce nechat potvrdit, že o ni stojíš.

## Ovládání

| akce | klávesa |
|---|---|
| chůze | `◀` `▶` nebo `A` `D` |
| skok | `MEZERNÍK` (nebo `↑` / `W`) |
| dvojskok | zmáčknout skok ještě jednou ve vzduchu |
| pauza / menu | `P` nebo `ESC`, nebo tlačítko **☰ Menu** vpravo nahoře |
| zvuk | `M` |
| celá obrazovka | `Ctrl` + `⌘` + `F` |

V pauze jsou tlačítka na pokračování, restart úrovně i návrat do hlavního menu.
V hlavním menu je tlačítko **Zkontrolovat aktualizace** a čísla verzí.

## O co ve hře jde

Kočička sbírá **rybičky** 🐟, **klubíčka** 🧶 (za 5) a **srdíčka** ♥, vyhýbá se
robotickým vysavačům, žabákům, včelkám a trní — a na konci každé úrovně hledá
**krabici** 📦, protože co jiného by kočka hledala.

- **Zvonečky** jsou v každé úrovni tři a jsou dobře schované.
- **Kartonové lávky** se pod kočkou po chvilce propadnou, **rohožka se šantou** ji vystřelí dopředu.
- **Polštářky** jsou checkpointy.
- Na nepřátele se dá **skočit shora**.
- Když dojdou srdíčka, hra pokračuje od posledního polštářku. Prohrát nejde.

Kdo drží směr, rozběhne se. Za úroveň jsou až tři tlapky: za krabici, za dost
rybiček a za průchod bez zásahu. V hlavním menu jde kočku myší drbat (hlavu a záda
ano, břicho ne). Postup se ukládá a úrovně jde vybírat v menu.

Příběh: někdo vzal Haničce krabici a ona jde po stopách.

6 úrovní: zahrada → tmavý les → noční město → cizí obývák → noční hory → Vánoce. Každá má podzemí, povrch a cestu vrchem.

---

## Pro vývoj

```bash
npm install        # jednou
npm start          # spustit aplikaci
npm run test:vse   # všechny místní testy najednou (pár vteřin) — před každým vydáním
npm test           # testy aktualizačního mechanismu (27 testů, podvržená síť)
npm run test:live  # ostrý test: opravdu stáhne hru z GitHubu a ověří ji
npm run test:sound # změří mňouknutí (každá nálada musí mít melodii)
npm run icon       # překreslit ikonu z kódu
npm run dist       # postavit .dmg lokálně do dist/
```

`npm test` běží i v CI. `npm run test:live` schválně **ne** — sahá na
`raw.githubusercontent.com`, který po pushnutí ještě chvíli servíruje starý
soubor, takže by v CI náhodně selhával. Pouštěj ho ručně po vydání, když si
chceš být jistý, že aktualizace opravdu dojde až na disk:

```bash
npm run release:game && git add -A && git commit -m "Nová verze hry" && git push
sleep 320 && npm run test:live
```

Hra samotná je **jeden soubor** [`game/index.html`](game/index.html) — čisté
canvas + JS, žádné knihovny. Jde otevřít i obyčejným dvojklikem v prohlížeči,
o Electronu nic neví.

### Struktura

```
game/index.html      hra (obsah, který se aktualizuje)
game/version.json    verze hry
src/main.js          Electron: okno, menu, spouštění aktualizací
src/preload.js       most k aplikaci + bublina s oznámením
src/updater.js       stahování a ověřování aktualizací
scripts/levels.py    generátor úrovní
scripts/okno.js      společný základ testů
release/manifest.json  co je aktuálně vydané (generované)
```

### Jak fungují aktualizace

Tiché výměny .app na macOS potřebují podpis od Apple. Hra je ale jen HTML, takže
se místo aplikace aktualizuje **její obsah**:

1. Aplikace při startu (a na tlačítko v menu) stáhne
   [`release/manifest.json`](release/manifest.json) z tohoto repozitáře.
2. Když je tam vyšší `gameVersion`, stáhne soubory hry do `userData`
   a **ověří jejich SHA-256** proti manifestu.
3. Nová verze se aktivuje až celá a najednou; hráčce vyskočí bublina
   s nabídkou restartu. Postup ve hře zůstává (je v `localStorage`).

Pojistky: soubory se smí stahovat **jen** z tohoto repozitáře, cesty s `..` se
odmítají, stažená hra musí obsahovat `<canvas>`, a když cokoliv selže, hraje se
dál stará verze. Vše pokryté v `npm test`.

Přeinstalovat aplikaci je potřeba jen při změně Electronového obalu — to hra
pozná podle `appVersion` a nabídne odkaz.

### Vydání nové verze hry (běžný případ)

```bash
# 1. uprav game/index.html
# 2. zvedni číslo v game/version.json  (1.1.0 → 1.2.0)
npm run release:game
git add -A && git commit -m "hra 1.2.0" && git push
```

Hotovo — při dalším spuštění to hráčka dostane sama. (Skript odmítne pokračovat,
kdyby se na zvednutí verze zapomnělo.)

### Vydání nové verze aplikace (vzácné)

Jen když se mění `src/` nebo Electron:

```bash
npm version patch --no-git-tag-version   # zvedne verzi v package.json
npm run release:game                     # promítne appVersion do manifestu
git add -A && git commit -m "aplikace 1.0.1" && git push
```

**Značku ani nic dalšího dělat nemusíš.** GitHub Actions po pushnutí na `main`
sám zjistí, že je v `package.json` nová verze, postaví `.dmg` pro Apple Silicon
i Intel, vydá je do [Releases](https://github.com/jirischor98-netizen/mnau/releases)
a označí verzi značkou. Když se verze nezměnila, workflow jen proběhne testy
a nic nevydá — běžné commity tedy nic nezveřejňují.

### Co si můžeš přepsat

Nahoře v `game/index.html` je blok `CONFIG` — jméno hry, podtitul, text vzkazu
na konci a jak často kočka při skoku mňouká.

> ⚠️ **Tenhle repozitář je veřejný** (to je podmínka toho, aby aktualizace
> fungovaly bez přihlašování). Cokoliv v `CONFIG` je tedy na internetu vidět —
> jestli má být vzkaz na konci soukromý, nech ho v repozitáři obecný a osobní
> verzi si drž jen lokálně (nebo repozitář přepni na soukromý a aktualizace
> hostuj jinde).

### Vlastní úrovně

Úrovně se skládají ve `scripts/levels.py` a `npm run levels` je zapíše do hry.
Přímo v `game/index.html` je neupravuj, další spuštění by je přepsalo.
Skript zkontroluje, že jde ke každé rybičce dojít a že pružina nemíří do stropu.
`npm run test:urovne` pak nechá bota projít všech šest.

### Snímky obrazovky

```bash
MNAU_SCREENSHOT=/tmp/snimek.png npm start
MNAU_SCREENSHOT=/tmp/pauza.png \
  MNAU_SCREENSHOT_JS='game.state=2; loadLevel(1,false); setTimeout(()=>game.state=6,200)' npm start
```

## Použité zdroje

Mňouknutí je skutečná nahrávka kocoura jménem Silas — natočil **Dan Crosby**,
[Meow.ogg](https://commons.wikimedia.org/wiki/File:Meow.ogg) z Wikimedia Commons,
licence [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Nahrávka je oříznutá, normalizovaná a zabalená do `game/index.html` v base64.
Hra z ní za běhu dělá různé nálady: mění výšku, délku a barvu zvuku.
Sdílíš-li ji dál, platí pro ni stejná licence.

Všechno ostatní — grafika, hudba i zbývající zvuky — vzniká za běhu v kódu.
