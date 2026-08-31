#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generátor úrovní.  Spouštět:  npm run levels

Úrovně jsou dlouhé (150–240 dlaždic) a vysoké (24 dlaždic = skoro dvě
obrazovky), takže ručně psát je jako textové řádky nejde. Tady se skládají
z funkcí — podlaha, plošina, schody, oblouk rybiček — a skript z nich vyrobí
znakové řádky a vloží je rovnou do game/index.html mezi značky.

Pravidlo, které drží hru hratelnou:  SPODNÍ CESTA MUSÍ JÍT VŽDY PROJÍT
jen během doprava a skákáním. Horní patra jsou bonus za šikovnost.
Skript si to sám kontroluje (viz zkontroluj()).
"""

import re, sys, os

TILE_H = 24          # výška všech úrovní v dlaždicích
DNO    = TILE_H - 1  # poslední řádek

# hodnoty ověřené měřením ve hře (viz commit „opravený dvojskok“)
MAX_DIRA   = 4       # nejširší díra v podlaze, kterou skočí i nešikovná ruka
MAX_SCHOD  = 3       # nejvyšší schod nahoru na spodní cestě


class Uroven:
    def __init__(self, jmeno, tema, sirka, napoveda):
        self.jmeno, self.tema, self.sirka, self.napoveda = jmeno, tema, sirka, napoveda
        self.m = [[' '] * sirka for _ in range(TILE_H)]
        self.profil = {}          # x -> horní řádek pevné země (pro kontrolu)

    # ---------------------------------------------------------- základ
    def set(self, x, y, ch):
        if 0 <= x < self.sirka and 0 <= y < TILE_H:
            self.m[y][x] = ch

    def podlaha(self, x0, x1, y):
        """Pevná zem od řádku y dolů až na dno."""
        for x in range(x0, x1 + 1):
            for yy in range(y, TILE_H):
                self.set(x, yy, '#')
            self.profil[x] = y

    def plosina(self, x0, x1, y):
        """Tenká plošinka, dá se proskočit zespodu."""
        for x in range(x0, x1 + 1):
            self.set(x, y, '=')

    def schody(self, x0, y0, pocet, dx=3, dy=-2, delka=2):
        """Stoupající řada plošinek."""
        for i in range(pocet):
            self.plosina(x0 + i*dx, x0 + i*dx + delka - 1, y0 + i*dy)

    def rada(self, x0, y, pocet, krok=2, ch='o'):
        for i in range(pocet):
            self.set(x0 + i*krok, y, ch)

    def oblouk(self, x0, x1, y_zaklad, vyska=4, ch='o'):
        """Oblouk rybiček nad dírou — sonicovská klasika."""
        n = max(2, (x1 - x0) // 2)
        for i in range(n + 1):
            u = i / n
            x = round(x0 + (x1 - x0) * u)
            y = round(y_zaklad - vyska * (4 * u * (1 - u)))
            self.set(x, y, ch)

    def pruzina(self, x):
        """
        Pružina NAHRAZUJE povrchovou dlaždici země, není postavená na ní.
        Kdyby stála nad zemí, zabírala by dlaždici ve výšce těla a fungovala
        by jako zeď — kočka by do ní narazila a zůstala stát.
        Takhle se přes ni přebíhá a odraz vystřelí nahoru a dopředu.
        """
        if x not in self.profil:
            raise ValueError(f"na x={x} není zem pro pružinu")
        self.set(x, self.profil[x], 'S')

    def naZem(self, x, ch):
        """Postaví znak na skutečný povrch v daném sloupci."""
        if x not in self.profil:
            raise ValueError(f"na x={x} není zem, nelze postavit '{ch}'")
        self.set(x, self.profil[x] - 1, ch)

    # ------------------------------------------------------- terén
    def teren(self, body):
        """
        Postaví povrch podle kontrolních bodů [(x, řádek), …]. Mezi nimi
        stoupá/klesá po jedné dlaždici a každý přechod dostane šikmý svah,
        takže z kopce je opravdu kopec, ne schodiště.
        """
        # 1) výška pro každý sloupec.
        #    Klíčové: v úseku stoupání se mění o JEDNU dlaždici na sloupec.
        #    Kdyby se změna rozprostřela (třeba 8 dlaždic na 14 sloupců),
        #    střídal by se svah s rovinkou a z kopce by bylo schodiště
        #    se zkosenými hranami. Takhle vznikne souvislý svah a za ním
        #    plošina až k dalšímu kontrolnímu bodu.
        h = [None] * self.sirka
        akt = body[0][1]
        for (xa, ya), (xb, yb) in zip(body, body[1:]):
            for x in range(xa, min(xb, self.sirka - 1) + 1):
                if   akt < yb: akt += 1
                elif akt > yb: akt -= 1
                h[x] = akt
        posl = akt
        for x in range(self.sirka):
            if h[x] is None: h[x] = posl

        # 2) zemina a profil
        for x in range(self.sirka):
            for y in range(h[x], TILE_H):
                self.set(x, y, '#')
            self.profil[x] = h[x]

        # 3) svahy do přechodů
        for x in range(self.sirka - 1):
            if h[x+1] == h[x] - 1:                     # stoupá doprava
                self.set(x, h[x] - 1, '/')
                self.profil[x] = h[x] - 1
            elif h[x+1] == h[x] + 1:                   # klesá doprava
                self.set(x + 1, h[x], '\\')
        self.vysky = h
        return h

    def tunel(self, x0, x1, strop, podlaha=None):
        """Vyhloubí v zemině chodbu. Dole zůstane podlaha, po které se chodí."""
        podlaha = podlaha if podlaha is not None else TILE_H - 1
        for x in range(x0, x1 + 1):
            for y in range(strop, podlaha):
                self.set(x, y, ' ')

    def podzemi(self, x0, x1, strop, vstup, vychod, podlaha=None):
        """
        Vyhloubí chodbu i s vchodem a východem. Hlídá si, že strop zůstane
        aspoň dvě dlaždice pod povrchem — jinak by tunel prokousl kopec
        a v zemi by zela díra.
        """
        podlaha = podlaha if podlaha is not None else TILE_H - 2
        for x in range(x0, x1 + 1):
            if self.vysky[x] > strop - 2:
                raise ValueError(
                    f"tunel {x0}–{x1}: na x={x} je povrch v řádku {self.vysky[x]}, "
                    f"strop {strop} by ho prokousl (nech strop aspoň {self.vysky[x]+2})")
        self.tunel(x0, x1, strop, podlaha + 1)
        self.propadlo(*vstup)
        self.propadlo(*vychod)

    def propadlo(self, x0, x1):
        """Díra v povrchu — cesta dolů do podzemí."""
        for x in range(x0, x1 + 1):
            y = self.vysky[x]
            while y < TILE_H and self.m[y][x] in '#/\\':
                self.set(x, y, ' ')
                y += 1

    def bodlaky(self, x0, x1, y):
        for x in range(x0, x1 + 1):
            self.set(x, y, '^')

    # ------------------------------------------------------------ výstup
    def radky(self):
        return [''.join(r) for r in self.m]


# ============================================================ kontroly
def zkontroluj(u):
    """Vrátí seznam problémů. Kontroluje to, co opravdu rozbíjí hratelnost."""
    p = []
    r = u.radky()
    znaky = {}
    for y in range(TILE_H):
        for x in range(u.sirka):
            c = r[y][x]
            if c != ' ':
                znaky[c] = znaky.get(c, 0) + 1

    if znaky.get('P', 0) != 1: p.append(f"start P: {znaky.get('P',0)} (má být 1)")
    if znaky.get('X', 0) != 1: p.append(f"cíl X: {znaky.get('X',0)} (má být 1)")

    # věci, které musí stát na pevném
    for y in range(TILE_H):
        for x in range(u.sirka):
            c = r[y][x]
            if c in 'PCRX^':
                pod = r[y+1][x] if y + 1 < TILE_H else '#'
                if pod not in '#=':
                    p.append(f"'{c}' na [{x},{y}] nestojí na zemi (pod ním '{pod}')")

    # díry v podlaze
    dira, zac = 0, 0
    for x in range(u.sirka):
        zem = any(r[y][x] == '#' for y in range(TILE_H))
        if not zem:
            if dira == 0: zac = x
            dira += 1
        else:
            if dira > MAX_DIRA:
                p.append(f"díra od x={zac} je {dira} dlaždic (max {MAX_DIRA})")
            dira = 0
    if dira > MAX_DIRA:
        p.append(f"díra na konci od x={zac} je {dira} dlaždic")

    # schody na spodní cestě
    xs = sorted(u.profil)
    for a, b in zip(xs, xs[1:]):
        if b == a + 1:
            stoupani = u.profil[a] - u.profil[b]
            if stoupani > MAX_SCHOD:
                p.append(f"schod nahoru na x={b} je {stoupani} dlaždic (max {MAX_SCHOD})")

    # nad pružinou musí být volno, jinak se hráč odrazí do stropu a spadne
    # zpátky na ni — nekonečné poskakování na místě
    for y in range(TILE_H):
        for x in range(u.sirka):
            if r[y][x] != 'S': continue
            for d in range(1, 11):
                if y - d >= 0 and r[y-d][x] in '#=':
                    p.append(f"pružina na [{x},{y}] má {d} dlaždic nad sebou strop — past")
                    break

    # odměny nesmí viset v prázdnu
    for y in range(TILE_H):
        for x in range(u.sirka):
            if r[y][x] not in 'oyh': continue
            if not any(r[y+d][x] in '#=' for d in range(1, 7) if y + d < TILE_H):
                if not any(r[y+d][x+dx] in '#=' for d in range(1,7) for dx in (-2,-1,1,2)
                           if y+d < TILE_H and 0 <= x+dx < u.sirka):
                    p.append(f"odměna na [{x},{y}] visí v prázdnu")
    return p


# ============================================================== úrovně
def uroven1():
    """
    Kopcovitá zahrada s podzemím.

      povrch    vlní se mezi řádky 7 a 20 — kopce se svahy, ne schody
      podzemí   chodby pod kopci; dolů se propadá dírou, ven vystřelí pružina
      koruny    plošinky nad hřebeny pro odvážné

    Povrchová cesta jde vždycky projít během doprava a skákáním.
    """
    u = Uroven("Zahrada a podzemí", "day", 170,
               "Kopce nahoru i dolů. Díry v zemi vedou do podzemí.")

    h = u.teren([(0,20), (12,20), (26,12), (40,12), (54,20), (66,20),
                 (80,7),  (96,7),  (112,20), (126,20), (138,15), (152,15),
                 (162,19), (169,19)])

    u.set(3, h[3]-1, 'P')
    u.set(152, h[152]-1, 'X')
    for x in (10, 90, 134):
        u.set(x, h[x]-1, 'C')

    # --- podzemí pod prvním kopcem (povrch je tam v řádku 12)
    #     Dno je schválně mělké: z pružiny na dně musí jít doskočit na povrch,
    #     jinak je jeskyně past.
    u.podzemi(22, 39, 16, vstup=(24,26), vychod=(35,37), podlaha=20)
    u.rada(28, 19, 4, 2)
    u.set(32, 18, 'y')
    u.set(36, 21, 'S')     # zapuštěná do dna, aby se na ni dalo vejít, ne narazit

    # --- podzemí pod druhým kopcem (povrch v řádku 7)
    u.podzemi(79, 97, 11, vstup=(81,83), vychod=(94,96), podlaha=15)
    u.rada(85, 14, 6, 2)
    u.set(89, 13, 'h')
    u.set(95, 16, 'S')     # taky v úrovni dna

    # --- povrch: rybičky po hřebenech a oblouky v údolích
    for x in range(28, 41, 2): u.set(x, h[x]-2, 'o')
    for x in range(82, 97, 2): u.set(x, h[x]-2, 'o')
    for a, b in [(54,66), (112,126)]:
        u.oblouk(a, b, 18, 4)

    # --- koruny nad hřebeny
    u.plosina(30, 40, 7);   u.rada(32, 6, 5)
    u.plosina(82, 94, 2);   u.set(88, 1, 'y')
    u.plosina(138, 146, 10); u.rada(140, 9, 4)   # končí před cílem, ať se musí sestoupit

    for x in (58, 120, 132):
        u.pruzina(x)
    for x in (48, 106, 146):
        u.naZem(x, 'R')
    return u


def uroven2():
    u = Uroven("Na střechách", "sunset", 180,
               "Střechy nahoře, ulice dole — obojí vede do cíle.")
    Z = 20
    # ulice = spodní cesta, po celé délce průchozí
    for a, b, y in [(0,32,Z), (36,70,Z), (74,110,Z-1), (114,150,Z), (154,179,Z-1)]:
        u.podlaha(a, b, y)
    u.set(3, Z-1, 'P')
    u.set(28, Z-1, 'C'); u.set(100, Z-2, 'C'); u.set(146, Z-1, 'C')
    u.set(176, Z-2, 'X')

    for a, b in [(33,35),(71,73),(111,113),(151,153)]:
        u.oblouk(a-1, b+1, Z-3, 3)

    # střechy = horní cesta
    u.plosina(12, 24, Z-6);  u.rada(14, Z-7, 5)
    u.plosina(30, 44, Z-8);  u.rada(32, Z-9, 6)
    u.plosina(50, 62, Z-10); u.set(56, Z-11, 'y')
    u.plosina(68, 82, Z-8);  u.rada(70, Z-9, 6)
    u.plosina(88, 100, Z-11); u.set(94, Z-12, 'h')
    u.plosina(106, 120, Z-8); u.rada(108, Z-9, 6)
    u.plosina(126, 140, Z-10); u.rada(128, Z-11, 6)
    u.plosina(146, 162, Z-7); u.rada(148, Z-8, 7)

    for x in (10, 48, 86, 124, 164): u.pruzina(x)

    u.set(20, Z-9, 'B'); u.set(58, Z-13, 'B'); u.set(96, Z-14, 'B'); u.set(134, Z-13, 'B')
    for x in (60, 130): u.naZem(x, 'R')
    return u


def uroven3():
    u = Uroven("Tmavý les", "forest", 200,
               "Tři patra korun. Trnité keře dole píchají.")
    Z = 20
    u.podlaha(0, 199, Z)                          # v lese se nepadá, jen píchá
    u.set(3, Z-1, 'P')
    u.set(34, Z-1, 'C'); u.set(96, Z-1, 'C'); u.set(160, Z-1, 'C')
    u.set(196, Z-1, 'X')

    for x in (26, 27, 62, 63, 64, 108, 109, 140, 141, 142, 178, 179):
        u.set(x, Z-1, '^')

    # koruny stromů ve třech výškách
    for i, x in enumerate(range(8, 190, 24)):
        vys = [5, 9, 13][i % 3]
        u.plosina(x, x + 9, Z - vys)
        u.rada(x + 2, Z - vys - 1, 4)
    u.set(60, Z-14, 'y'); u.set(132, Z-14, 'h'); u.set(180, Z-10, 'y')

    for x in (20, 56, 100, 136, 172): u.pruzina(x)
    for x in (44, 88, 132, 168): u.naZem(x, 'R')
    for x, y in [(40, Z-8), (80, Z-12), (120, Z-8), (156, Z-12)]:
        u.set(x, y, 'B')
    return u


def uroven4():
    u = Uroven("V obýváku", "room", 200,
               "Police jsou patra. Přes tenké se dá proskočit zespodu.")
    Z = 20
    for a, b, y in [(0,40,Z),(44,86,Z),(90,132,Z),(136,178,Z),(182,199,Z)]:
        u.podlaha(a, b, y)
    u.set(3, Z-1, 'P')
    u.set(36, Z-1, 'C'); u.set(110, Z-1, 'C'); u.set(174, Z-1, 'C')
    u.set(196, Z-1, 'X')
    for a in (41, 87, 133, 179):
        u.oblouk(a-1, a+3, Z-3, 3)

    # regály: dlouhé police ve dvou výškách, prostřídané
    for i, x in enumerate(range(6, 190, 16)):
        y = Z - (6 if i % 2 == 0 else 11)
        u.plosina(x, x + 11, y)
        u.rada(x + 2, y - 1, 4)
    u.set(70, Z-12, 'y'); u.set(150, Z-12, 'h')

    for x in (24, 78, 128, 186): u.pruzina(x)
    for x in (30, 60, 100, 145, 190): u.naZem(x, 'R')
    u.set(44, Z-7, 'R'); u.set(170, Z-7, 'R')     # na policích v řadě Z-6
    u.set(116, Z-12, 'B')
    return u


def uroven5():
    u = Uroven("Cesta ke hvězdám", "night", 240,
               "Poslední. Nahoře čeká něco jen pro tebe.")
    Z = 20
    for a, b, y in [(0,30,Z),(34,64,Z-1),(68,100,Z),(104,140,Z-1),
                    (144,176,Z),(180,214,Z-2),(218,239,Z-3)]:
        u.podlaha(a, b, y)
    u.set(3, Z-1, 'P')
    u.set(26, Z-1, 'C'); u.set(96, Z-1, 'C'); u.set(170, Z-1, 'C'); u.set(210, Z-3, 'C')
    u.set(236, Z-4, 'X')
    for a in (31, 65, 101, 141, 177, 215):
        u.oblouk(a-1, a+3, Z-4, 3)

    for x in (20, 22, 50, 52, 88, 90, 130, 132, 186, 188):
        u.naZem(x, '^')

    # stoupající patra až ke hvězdám
    u.schody(8, Z-4, 4)
    u.plosina(24, 34, Z-8);  u.rada(26, Z-9, 5)
    u.plosina(42, 54, Z-11); u.set(48, Z-12, 'y')
    u.plosina(62, 74, Z-8);  u.rada(64, Z-9, 5)
    u.plosina(82, 96, Z-12); u.set(89, Z-13, 'h')
    u.plosina(104, 118, Z-9); u.rada(106, Z-10, 6)
    u.plosina(126, 140, Z-13); u.rada(128, Z-14, 6)
    u.plosina(148, 164, Z-9); u.rada(150, Z-10, 7)
    u.plosina(172, 188, Z-13); u.set(180, Z-14, 'y')
    u.plosina(196, 212, Z-10); u.rada(198, Z-11, 7)
    u.plosina(220, 236, Z-15); u.rada(222, Z-16, 7)

    for x in (16, 56, 100, 146, 192, 218): u.pruzina(x)
    for x in (46, 112, 158, 206): u.naZem(x, 'R')
    for x, y in [(38, Z-14), (90, Z-16), (152, Z-15), (200, Z-17)]:
        u.set(x, y, 'B')
    return u


# ============================================================== zápis
def js(u):
    radky = ",\n".join('  "%s"' % r.replace('\\', '\\\\').replace('"', '\\"') for r in u.radky())
    return ('{\n  name: "%s", theme: "%s",\n  hint: "%s",\n  rows: [\n%s\n  ]\n}'
            % (u.jmeno, u.tema, u.napoveda, radky))


# Které úrovně už jsou v novém, dlouhém stylu. Zbytek se bere z
# scripts/urovne_puvodni.js — až se nový styl schválí, seznam se rozšíří
# a ten soubor se smaže.
NOVE = [uroven1]


def main():
    korenova = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    urovne = [f() for f in NOVE]

    problemy = 0
    for u in urovne:
        p = zkontroluj(u)
        odmen = sum(r.count('o') + r.count('y')*5 for r in u.radky())
        print(f"[{u.jmeno}]  {u.sirka}×{TILE_H} dlaždic  ({u.sirka*40} px), rybiček {odmen}")
        for x in p:
            print("   ! " + x); problemy += 1
        if not p:
            print("   ✓ bez připomínek")

    if problemy:
        print(f"\n✗ {problemy} problém(ů) — nezapisuji")
        return 1

    casti = [js(u) for u in urovne]
    zbytek = os.path.join(korenova, "scripts", "urovne_puvodni.js")
    if os.path.exists(zbytek):
        stare = open(zbytek, encoding="utf-8").read()
        stare = re.sub(r"^/\*[\s\S]*?\*/\s*", "", stare).strip()
        if stare:
            casti.append(stare)
            print(f"  (k tomu {stare.count('name:')} původních úrovní beze změny)")
    blok = "const LEVELS = [\n" + ",\n".join(casti) + "\n];"
    cesta = os.path.join(korenova, "game", "index.html")
    s = open(cesta, encoding="utf-8").read()
    novy, n = re.subn(r"/\* @@LEVELS@@ \*/[\s\S]*?/\* @@KONEC-LEVELS@@ \*/",
                      "/* @@LEVELS@@ */\n" + blok + "\n/* @@KONEC-LEVELS@@ */",
                      s, count=1)
    if n != 1:
        print("✗ v game/index.html chybí značky @@LEVELS@@ / @@KONEC-LEVELS@@")
        return 1
    open(cesta, "w", encoding="utf-8").write(novy)
    print(f"\n✓ zapsáno do game/index.html ({len(blok)/1024:.1f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
