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
        x = self.rovina(x)
        y = self.vysky[x]
        self.set(x, y, 'S')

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

    def dira(self, x0, x1):
        """Propast až na dno — jediné místo, kde se dá opravdu spadnout."""
        for x in range(x0 - 1, x1 + 2):
            if self.vysky[x] != self.vysky[x0]:
                raise ValueError(f"díra {x0}–{x1} není na rovině (x={x})")
        for x in range(x0, x1 + 1):
            for y in range(TILE_H):
                self.set(x, y, ' ')
            self.profil.pop(x, None)

    def rovina(self, x, okraj=1):
        """Nejbližší sloupec, kde je rovná a volná zem (kus od svahu i díry)."""
        for d in range(0, 9):
            for xx in ((x, ) if d == 0 else (x + d, x - d)):
                if not okraj <= xx < self.sirka - okraj: continue
                y = self.vysky[xx]
                if (self.m[y-1][xx] == ' ' and
                    all(self.vysky[k] == y and self.m[y][k] == '#' and self.m[y-1][k] not in '/\\'
                        for k in range(xx - okraj, xx + okraj + 1))):
                    return xx
        raise ValueError(f"kolem x={x} není rovná volná zem")

    def stoji(self, x, ch):
        """Postaví věc na povrch, případně kousek vedle na rovinu."""
        x = self.rovina(x)
        self.set(x, self.vysky[x] - 1, ch)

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
                if y - d >= 0 and r[y-d][x] == '#':   # tenkou plošinou se proletí
                    p.append(f"pružina na [{x},{y}] má {d} dlaždic nad sebou strop — past")
                    break

    p += dosazitelnost(u)
    return p


def dosazitelnost(u):
    """
    Dojde kočka ke každé odměně? Projde graf míst, kde se dá stát, s opatrným
    odhadem skoku (dvojskok 5 dlaždic nahoru, pružina 10) a řekne, co zbylo.
    """
    r = u.radky(); W = u.sirka
    pevne = '#=S/\\'
    stoj = {(x, y) for y in range(1, TILE_H) for x in range(W)
            if r[y][x] in pevne and r[y-1][x] not in '#S/\\'}
    for y in range(TILE_H):                       # pojízdné plošiny
        for x in range(W):
            if r[y][x] in 'MV':
                rx, ry = (3, 0) if r[y][x] == 'M' else (0, 2)
                stoj |= {(x+i, y+j) for i in range(-rx, 3+rx) for j in range(-ry, ry+1)}
    podle_x = {}
    for x, y in stoj: podle_x.setdefault(x, []).append(y)
    start = next((x, y+1) for y in range(TILE_H) for x in range(W) if r[y][x] == 'P')

    def volno(x, y0, y1):                         # svislice bez pevného stropu
        return all(r[y][x] not in '#S' for y in range(max(0, min(y0, y1)), max(y0, y1)))

    videno, fronta = {start}, [start]
    while fronta:
        x, y = fronta.pop()
        nahoru = 10 if r[y][x] == 'S' else 5
        for x2 in range(max(0, x-7), min(W, x+8)):
            for y2 in podle_x.get(x2, ()):
                if (x2, y2) in videno or y - y2 > nahoru: continue
                vrch = min(y, y2) - 1
                if y2 <= y and not (volno(x, vrch, y-1) or volno(x2, vrch, y-1)): continue
                if y2 > y and not volno(x2, y-1, y2-1): continue
                lo, hi = sorted((x, x2))          # vodorovný let v nejvyšším bodě
                if any(r[max(0, vrch)][k] in '#S' for k in range(lo, hi+1)): continue
                videno.add((x2, y2)); fronta.append((x2, y2))
    p = []
    for y in range(TILE_H):
        for x in range(W):
            if r[y][x] in 'oyhXC' and not any(
                    (x+dx, y+dy) in videno and (dy < 6 or r[y+dy][x+dx] == 'S')
                    for dx in range(-2, 3) for dy in range(0, 11) if 0 <= x+dx < W and y+dy < TILE_H):
                p.append(f"'{r[y][x]}' na [{x},{y}] je nedosažitelné")
    return p


# ============================================================== úrovně
def zaklad(u, h, start, cil, polstarky, vysavace=(), bodlaky=(), pruziny=(), srsni=()):
    """Věci, které má každá úroveň — postavené na povrch terénu."""
    u.stoji(start, 'P'); u.stoji(cil, 'X')
    for x in polstarky: u.stoji(x, 'C')
    for x in vysavace:  u.stoji(x, 'R')
    for x in bodlaky:   u.stoji(x, '^')
    for x in pruziny:   u.pruzina(x)
    for x, y in srsni:  u.set(x, y, 'B')


def hreben(u, h, x0, x1, krok=2):
    """Rybičky těsně nad povrchem — vedou oko i tlapky po cestě."""
    for x in range(x0, x1 + 1, krok):
        u.set(x, h[x] - 2, 'o')


def uroven1():
    """Kopcovitá zahrada: povrch, dvě jeskyně, plošinky nad hřebeny."""
    u = Uroven("Zahrada a podzemí", "day", 170,
               "Drž směr a kočka se rozběhne. Díry v zemi vedou do podzemí.")
    h = u.teren([(0,20), (12,20), (26,12), (40,12), (54,20), (66,20),
                 (80,7),  (96,7),  (112,20), (126,20), (138,15), (152,15),
                 (162,19), (169,19)])
    u.podzemi(22, 39, 16, vstup=(24,26), vychod=(35,37), podlaha=20)
    u.rada(28, 19, 4, 2); u.set(31, 17, 'y'); u.set(36, 21, 'S')
    u.podzemi(79, 97, 11, vstup=(81,83), vychod=(94,96), podlaha=15)
    u.rada(85, 14, 5, 2); u.set(89, 12, 'h'); u.set(95, 16, 'S')

    hreben(u, h, 13, 19); hreben(u, h, 41, 47); hreben(u, h, 97, 107)
    hreben(u, h, 28, 33); hreben(u, h, 85, 92)
    u.oblouk(54, 62, 17, 4); u.oblouk(114, 122, 17, 4)

    u.plosina(28, 33, 8);  u.rada(28, 7, 3)
    u.plosina(85, 92, 3);  u.set(88, 2, 'y')
    u.plosina(138, 145, 11); u.rada(139, 10, 4)
    zaklad(u, h, 3, 155, (10, 76, 129), vysavace=(52, 112, 142), pruziny=(58, 118))
    return u


def uroven2():
    """Střechy: sedlové střechy místo kopců, půdy pod nimi, průrvy mezi domy."""
    u = Uroven("Na střechách", "sunset", 210,
               "Pod střechami jsou půdy. Dolů se dá sklouznout s rozběhem.")
    h = u.teren([(0,19), (16,19), (30,13), (36,13), (52,19), (64,19),
                 (80,11), (92,11), (108,18), (124,18), (140,12), (150,12),
                 (164,8), (176,8), (196,19), (209,19)])
    for a, b in ((56,59), (114,117), (144,147)):
        u.dira(a, b)
        u.oblouk(a-1, b+1, h[a]-2, 3)
    # půdy
    u.podzemi(72, 91, 14, vstup=(74,76), vychod=(87,89), podlaha=17)
    u.rada(78, 16, 5, 2); u.set(82, 15, 'y'); u.set(88, 18, 'S')
    u.podzemi(155, 175, 12, vstup=(158,160), vychod=(170,172), podlaha=16)
    u.rada(162, 15, 4, 2); u.set(165, 13, 'h'); u.set(171, 17, 'S')
    # markýzy a prkna nad ulicí
    u.plosina(6, 12, 15);   u.rada(7, 14, 3)
    u.plosina(15, 21, 11);  u.rada(16, 10, 3)
    u.plosina(44, 50, 15);  u.rada(45, 14, 3)
    u.plosina(52, 58, 11);  u.set(55, 10, 'y')
    u.set(62, 13, 'M')
    u.plosina(78, 86, 7);   u.rada(79, 6, 4)
    u.plosina(100, 107, 14); u.rada(101, 13, 4)
    u.plosina(110, 117, 10); u.rada(111, 9, 4)
    u.set(121, 9, 'M')
    u.plosina(132, 141, 8);  u.rada(133, 7, 5)
    u.plosina(186, 193, 15); u.rada(187, 14, 4)
    hreben(u, h, 30, 36); hreben(u, h, 37, 41); hreben(u, h, 93, 97); hreben(u, h, 177, 185)
    zaklad(u, h, 3, 203, (28, 66, 106, 137, 178-4), vysavace=(48, 82, 134, 198),
           pruziny=(110, 190), srsni=((20,8), (98,9), (128,6), (168,4)))
    return u


def uroven3():
    """Les: koruny stromů, trnité mýtiny a dlouhá jeskyně pod starým dubem."""
    u = Uroven("Tmavý les", "forest", 230,
               "Trní přeskoč. Pod kořeny vede nejdelší jeskyně ve hře.")
    h = u.teren([(0,18), (14,18), (24,21), (40,21), (56,13), (100,13),
                 (112,21), (140,21), (152,15), (162,15), (174,9), (190,9),
                 (210,20), (229,20)])
    # dlouhá dvoupatrová jeskyně pod hřebenem
    u.podzemi(52, 98, 16, vstup=(56,58), vychod=(92,94), podlaha=20)
    u.propadlo(74, 76)
    u.rada(60, 19, 6, 2); u.rada(79, 19, 5, 2)
    u.plosina(62, 68, 18); u.set(65, 17, 'y')
    u.plosina(80, 86, 18); u.set(83, 17, 'h')
    u.set(75, 21, 'S'); u.set(93, 21, 'S')
    # koruny
    u.plosina(16, 23, 14);  u.rada(17, 13, 4)
    u.plosina(26, 33, 17);  u.rada(27, 16, 4)
    u.plosina(34, 41, 13);  u.rada(35, 12, 4)
    u.plosina(60, 68, 9);   u.rada(61, 8, 4)
    u.plosina(70, 73, 6);   u.set(71, 5, 'y')
    u.plosina(80, 89, 9);   u.rada(81, 8, 5)
    u.plosina(110, 116, 17); u.rada(111, 16, 3)
    u.plosina(119, 126, 13); u.rada(120, 12, 4)
    u.set(130, 12, 'M')
    u.plosina(138, 145, 11); u.rada(139, 10, 4)
    u.plosina(150, 157, 8);  u.set(153, 7, 'y')
    u.plosina(176, 186, 5);  u.rada(177, 4, 5)
    u.plosina(204, 210, 15); u.rada(205, 14, 3)
    hreben(u, h, 41, 48); hreben(u, h, 100, 107); hreben(u, h, 191, 201)
    zaklad(u, h, 3, 222, (12, 53, 98, 142, 172+10, 206),
           vysavace=(34, 68, 122, 158, 214), pruziny=(46-8, 134),
           bodlaky=(28, 29, 85, 86, 117, 118, 128, 129, 156, 157, 188),
           srsni=((30,10), (76,4), (106,10), (146,6), (196,8)))
    return u


def uroven4():
    """Obývák: hory polštářů, police ve třech patrech, tunely pod gaučem."""
    u = Uroven("V obýváku", "room", 210,
               "Police jsou patra. Pod gaučem je tajná chodba.")
    h = u.teren([(0,20), (18,20), (28,16), (38,16), (48,20), (70,20),
                 (84,12), (106,12), (120,20), (136,20), (146,14), (158,14),
                 (170,18), (209,18)])
    for a, b in ((58,61), (126,129), (182,185)):
        u.dira(a, b)
        u.oblouk(a-1, b+1, h[a]-2, 3)
    u.podzemi(79, 104, 15, vstup=(82,84), vychod=(100,102), podlaha=19)
    u.rada(86, 18, 6, 2); u.plosina(89, 95, 17); u.set(92, 16, 'y'); u.set(101, 20, 'S')
    # regály
    u.plosina(6, 14, 16);   u.rada(7, 15, 4)
    u.plosina(16, 24, 12);  u.rada(17, 11, 4)
    u.plosina(28, 38, 11);  u.rada(29, 10, 5)
    u.plosina(42, 50, 15);  u.rada(43, 14, 4)
    u.plosina(48, 56, 11);  u.set(52, 10, 'h')
    u.set(62, 12, 'V')
    u.plosina(66, 74, 8);   u.rada(67, 7, 4)
    u.plosina(84, 92, 8);   u.rada(85, 7, 4)
    u.plosina(95, 103, 5);  u.set(99, 4, 'y')
    u.plosina(110, 118, 13); u.rada(111, 12, 4)
    u.plosina(122, 130, 15); u.rada(123, 14, 4)
    u.set(134, 11, 'M')
    u.plosina(144, 154, 9);  u.rada(145, 8, 5)
    u.plosina(158, 166, 12); u.rada(159, 11, 4)
    u.plosina(170, 178, 13); u.rada(171, 12, 4)
    u.plosina(182, 191, 10); u.set(187, 9, 'y')
    hreben(u, h, 106, 113)
    zaklad(u, h, 3, 202, (16, 54, 96, 122, 166, 180),
           vysavace=(34, 52, 92, 116, 152, 175, 192), pruziny=(64, 134, 178-4),
           srsni=((40,8), (78,5), (140,6)))
    u.set(33, 10, 'R'); u.set(149, 8, 'R')
    return u


def uroven5():
    """Noc: celá úroveň stoupá — začíná v údolí a končí mezi hvězdami."""
    u = Uroven("Cesta ke hvězdám", "night", 250,
               "Pořád nahoru. Na konci čeká něco jen pro tebe.")
    h = u.teren([(0,21), (16,21), (26,17), (38,17), (48,21), (62,21),
                 (76,13), (100,13), (112,19), (132,19), (146,12), (156,12),
                 (166,16), (180,16), (194,9), (212,9), (226,5), (249,5)])
    for a, b in ((54,57), (122,125), (174,177)):
        u.dira(a, b)
        u.oblouk(a-1, b+1, h[a]-2, 3)
    u.podzemi(72, 100, 16, vstup=(76,78), vychod=(95,97), podlaha=20)
    u.rada(80, 19, 7, 2); u.plosina(84, 90, 18); u.set(87, 17, 'y'); u.set(96, 21, 'S')
    u.podzemi(192, 212, 13, vstup=(195,197), vychod=(207,209), podlaha=17)
    u.rada(199, 16, 4, 2); u.set(202, 14, 'h'); u.set(208, 18, 'S')
    # obláčky
    u.plosina(8, 14, 17);   u.rada(9, 16, 3)
    u.plosina(18, 25, 13);  u.rada(19, 12, 4)
    u.plosina(29, 36, 10);  u.set(32, 9, 'y')
    u.plosina(44, 51, 16);  u.rada(45, 15, 4)
    u.set(56, 14, 'M')
    u.plosina(64, 70, 10);  u.rada(65, 9, 3)
    u.plosina(80, 88, 9);   u.rada(81, 8, 4)
    u.plosina(92, 99, 5);   u.set(95, 4, 'h')
    u.plosina(104, 111, 10); u.rada(105, 9, 4)
    u.plosina(114, 121, 14); u.rada(115, 13, 4)
    u.set(126, 13, 'V')
    u.plosina(132, 139, 9);  u.rada(133, 8, 4)
    u.plosina(144, 153, 7);  u.rada(145, 6, 5)
    u.plosina(160, 167, 11); u.rada(161, 10, 4)
    u.set(174, 10, 'M')
    u.plosina(182, 188, 8);  u.set(185, 7, 'y')
    u.plosina(198, 206, 5);  u.rada(199, 4, 4)
    hreben(u, h, 100, 106); hreben(u, h, 156, 160); hreben(u, h, 218, 238)
    zaklad(u, h, 3, 242, (14, 50, 92, 119, 154, 178, 215),
           vysavace=(34, 60-1, 90, 116, 168, 205, 230),
           bodlaky=(30, 31, 84, 85, 129, 130, 150, 151, 222, 223),
           pruziny=(47-1+17, 135-2), srsni=((40,12), (74,7), (110,6), (158,5), (192,4), (214,4)))
    return u


# ============================================================== zápis
def js(u):
    radky = ",\n".join('  "%s"' % r.replace('\\', '\\\\').replace('"', '\\"') for r in u.radky())
    return ('{\n  name: "%s", theme: "%s",\n  hint: "%s",\n  rows: [\n%s\n  ]\n}'
            % (u.jmeno, u.tema, u.napoveda, radky))


UROVNE = [uroven1, uroven2, uroven3, uroven4, uroven5]


def main():
    korenova = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    urovne = [f() for f in UROVNE]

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
    blok = "const LEVELS = [\n" + ",\n".join(casti) + "\n];"
    cesta = os.path.join(korenova, "game", "index.html")
    s = open(cesta, encoding="utf-8").read()
    novy, n = re.subn(r"/\* @@LEVELS@@ \*/[\s\S]*?/\* @@KONEC-LEVELS@@ \*/",
                      # lambda, ne řetězec: re.sub si jinak zpětná lomítka v náhradě
                      # vyloží jako escape a z map zmizí všechny svahy dolů
                      lambda _: "/* @@LEVELS@@ */\n" + blok + "\n/* @@KONEC-LEVELS@@ */",
                      s, count=1)
    if n != 1:
        print("✗ v game/index.html chybí značky @@LEVELS@@ / @@KONEC-LEVELS@@")
        return 1
    open(cesta, "w", encoding="utf-8").write(novy)
    print(f"\n✓ zapsáno do game/index.html ({len(blok)/1024:.1f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
