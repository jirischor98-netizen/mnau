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

TILE_H = 34          # výška všech úrovní v dlaždicích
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
        if 0 <= x < self.sirka and 0 <= y < TILE_H and self.m[y][x] != 'Z':   # zvoneček nic nepřepíše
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

    def zVysek(self, h):
        """Terén z hotového seznamu výšek (řádek povrchu pro každý sloupec)."""
        assert len(h) == self.sirka and min(h) >= 2 and max(h) <= TILE_H-2, (min(h), max(h))
        self.vysky = h
        for x in range(self.sirka):
            for y in range(h[x], TILE_H): self.set(x, y, '#')
            self.profil[x] = h[x]
        for x in range(self.sirka - 1):
            if h[x+1] == h[x] - 1: self.set(x, h[x]-1, '/')
            elif h[x+1] == h[x] + 1: self.set(x+1, h[x], '\\')
            else: assert h[x] == h[x+1], f"skok výšky na x={x}"

    def propadlo2(self, x0, x1, y0, y1):
        """Šachta mezi řádky y0 a y1 (včetně horního, bez spodního)."""
        for x in range(x0, x1+1):
            for y in range(y0, y1): self.set(x, y, ' ')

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
    if znaky.get('Z', 0) != 3: p.append(f"zvonečky: {znaky.get('Z',0)} (mají být 3)")
    if znaky.get('X', 0) != 1: p.append(f"cíl X: {znaky.get('X',0)} (má být 1)")

    # věci, které musí stát na pevném
    for y in range(TILE_H):
        for x in range(u.sirka):
            c = r[y][x]
            if c in 'PCRX^J>':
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


def bezpecno(u, x, okoli=6):
    """Dá se sem dát polštářek? Rovina a nikdo a nic nebezpečného poblíž."""
    if x < okoli or x >= u.sirka-okoli or u.m[u.vysky[x]-1][x] not in ' o': return False
    if len({u.vysky[k] for k in (x-1, x, x+1)}) > 1: return False
    for k in range(x-okoli, x+okoli+1):
        v = u.vysky[k]
        if any(u.m[r][k] in 'JR^SX>' for r in range(v-3, v+1)): return False
        if abs(k-x) < 3 and u.m[v][k] != '#': return False
    return True


class Stavba:
    """
    Skládá dlouhou úroveň ze sekcí. Terén se staví zleva doprava (kurzor x, y),
    věci na něm se zapíšou bokem a postaví až na hotový povrch. Každá sekce má
    aspoň dvě patra: spodní cesta jde vždycky projít, horní a podzemní jsou
    za odvahu a za rybičky.
    """
    def __init__(self, y):
        self.x, self.y, self.h, self.potom, self.diry = 0, y, [], [], []

    # --- terén
    def rov(self, n):
        self.h += [self.y]*n; self.x += n; return self
    def nah(self, n):
        for _ in range(n): self.y -= 1; self.h.append(self.y)
        self.x += n; return self
    def dol(self, n):
        for _ in range(n): self.y += 1; self.h.append(self.y)
        self.x += n; return self
    def propast(self, n=4):
        x = self.x; self.rov(n); self.diry.append((x, x+n-1))
        self.pak(lambda u, y=self.y: u.oblouk(x-1, x+n, y-3, 3)); return self
    def pak(self, f): self.potom.append(f); return self
    def vec(self, dx, ch):
        x = self.x + dx; self.pak(lambda u: u.stoji(x, ch)); return self
    def pruz(self, dx):
        x = self.x + dx; self.pak(lambda u: u.pruzina(x)); return self
    def plos(self, dx, n, nad, ryby=True, ch=None):
        """Plošinka `nad` dlaždic nad povrchem kurzoru."""
        x, y = self.x + dx, self.y - nad
        def f(u):
            u.plosina(x, x+n-1, y)
            if ryby: u.rada(x+1, y-1, (n-1)//2, 2)
            if ch: u.set(x + n//2, y-1, ch)
        self.pak(f); return self
    def dej(self, dx, nad, ch):
        x, y = self.x + dx, self.y - nad
        self.pak(lambda u: u.set(x, y, ch)); return self
    def stopa(self, x0, x1, krok=3):
        self.pak(lambda u: [u.set(x, u.vysky[x]-2, 'o') for x in range(x0, x1, krok) if u.m[u.vysky[x]-2][x] == ' ' and u.m[u.vysky[x]][x] == '#']); return self

    # --- sekce
    def louka(self, n, vrag='R', plosiny=1, odmena=None):
        self.stopa(self.x+2, self.x+n-2, 3)
        if vrag: self.vec(int(n*.55), vrag)
        if plosiny:
            self.plos(3, 7, 5); self.plos(n//2+1, 7, 9, ch=odmena, ryby=odmena is None)
        if plosiny > 1: self.plos(4, 5, 13)
        return self.rov(n)

    def kopec(self, v, vrch, dolu=None, jeskyne=True, odmena='y', plos=True):
        """Kopec; uvnitř jeskyně (u vysokých o dvou patrech)."""
        a = self.x; self.nah(v); xv, yv = self.x, self.y
        self.stopa(a+2, a+v, 2)
        if jeskyne and vrch >= 15:
            dve = v >= 9
            strop, dno = yv+4, yv + (10 if dve else 8)
            x0, x1 = xv-2, xv+vrch
            def f(u):
                u.podzemi(x0, x1, strop, vstup=(xv+2, xv+4), vychod=(x1-5, x1-3), podlaha=dno-1)
                u.rada(xv+6, dno-1, max(2, (vrch-14)//2), 2)
                u.set(x1-4, dno, 'S')
                if dve:
                    u.plosina(xv+6, x1-8, dno-4); u.set((xv+x1)//2-1, dno-5, odmena); u.rada(xv+7, dno-5, 2, 2)
                else: u.set((xv+x1)//2-1, dno-3, odmena)
            self.pak(f)
        if plos: self.plos(vrch//2-4, 8, 5); 
        self.rov(vrch); self.stopa(self.x, self.x + (v if dolu is None else dolu), 2)
        return self.dol(v if dolu is None else dolu)

    def propasti(self, k, sirka=4, ostrov=7, horni='M', vrag=None):
        """Řada propastí s ostrůvky; nad nimi koberec nebo kartonové lávky."""
        self.rov(3)
        for i in range(k):
            if horni == 'M': self.dej(1, 7, 'M')
            elif horni == 'c': self.dej(0, 5, 'c'); self.dej(4, 5, 'c')
            elif horni == 'V': self.dej(0, 5, 'V')
            self.propast(sirka)
            if vrag and i < k-1: self.vec(ostrov//2, vrag)
            self.plos(1, 5, 10 if horni == 'M' else 9); self.rov(ostrov)
        return self

    def vez(self, pater=4, odmena='Z', n=20):
        """Výstup do výšky: plošinky cik-cak, nahoře odměna."""
        while self.y - 4*pater < 3: pater -= 1               # ať vršek nevyčnívá z mapy
        self.pruz(2)
        for i in range(pater):
            self.plos(6 + (i%2)*6, 6, 4+i*4, ryby=i%2 == 0, ch=odmena if i == pater-1 else None)
        self.stopa(self.x+5, self.x+n-2, 3)
        return self.rov(n)

    def dul(self, n=38, odmena='Z'):
        """Dvoupatrové podzemí pod rovinou, ven po dvou pružinách."""
        x, y = self.x, self.y
        assert y <= 19, f"důl potřebuje povrch nejníž v řádku 19 (je {y})"
        def f(u):
            u.tunel(x+3, x+n-5, y+3, y+7); u.tunel(x+6, x+n-3, y+9, y+13)
            u.propadlo2(x+4, x+6, y, y+7); u.propadlo2(x+17, x+19, y+6, y+9)
            u.propadlo2(x+n-10, x+n-8, y, y+7); u.propadlo2(x+n-7, x+n-5, y+6, y+9)
            u.set(x+n-9, y+7, 'S'); u.set(x+n-6, y+13, 'S')
            u.rada(x+8, y+6, 4, 2); u.rada(x+21, y+5, 2, 2); u.rada(x+9, y+12, 3, 2); u.rada(x+22, y+12, 3, 2)
            u.set(x+8, y+10, odmena); u.plosina(x+7, x+10, y+11); u.set(x+14, y+12, 'R')
        self.pak(f); self.plos(n//2-3, 7, 5); self.stopa(x+9, x+n-12, 3)
        return self.rov(n)

    def most(self, n=24, odmena='y'):
        """Kartonový most přes trnitou rokli; dole se dá taky projít."""
        self.rov(2); a = self.x
        for i in range((n+6)//5): self.dej(1+i*5, 0, 'c')
        self.dol(4)
        for d in range(4, n-4, 7): self.vec(d, '^'); self.vec(d+1, '^')
        x, y = self.x, self.y
        self.pak(lambda u: [u.set(xx, y-7, 'o') for xx in range(x, x+n, 3)]); self.dej(n//2, 10, odmena)
        self.plos(n//2-3, 7, 9, ryby=False)
        self.rov(n).nah(4); return self.rov(2)

    def sjezd(self, v, n=22):
        """Rohožka se šantou, dlouhý sjezd a za ním rovina na setrvačnost."""
        self.rov(3).vec(0, '>'); self.rov(3); a = self.x
        self.stopa(a, a+v+n, 2); self.dol(v); self.plos(n//2-4, 9, 6); self.vec(n-4, 'J')
        return self.rov(n)

    def terasy(self, k, vyska=3, delka=9, vrag='J', smer=1):
        """Stupňovitý svah: rampa, terasa, rampa…"""
        for i in range(k):
            (self.nah if smer > 0 else self.dol)(vyska); self.stopa(self.x+1, self.x+delka-1, 3)
            if vrag and i % 2 == 0: self.vec(delka//2, vrag)
            if i % 2 == 1: self.plos(1, 6, 5)
            self.rov(delka)
        return self

    def nebe(self, x0, x1, y, odmena=None):
        """Vrchní cesta přes několik sekcí: lávky, plošinky a koberce."""
        def f(u):
            x, i = x0, 0
            while x < x1:
                if i % 4 == 3: u.set(x+3, y, 'M'); x += 13
                elif i % 4 == 1: u.set(x, y, 'c'); u.set(x+1, y-2, 'o'); x += 7
                else: u.plosina(x, x+6, y); u.rada(x+1, y-1, 3, 2); x += 11
                i += 1
            if odmena: u.plosina(x, x+4, y); u.set(x+2, y-1, odmena)
        return self.pak(f)

    def hotovo(self, jmeno, tema, napoveda, pohled, polstarky):
        self.rov(3)
        u = Uroven(jmeno, tema, self.x, napoveda); u.pohled = pohled
        u.zVysek(self.h)
        for a, b in self.diry: u.dira(a, b)
        # napřed tunely a plošinky, pak věci na povrchu, ať se jim vyhnou
        for f in self.potom: f(u)
        u.stoji(3, 'P'); u.stoji(self.x-12, 'X')
        kr = self.x/(polstarky+1)
        for i in range(1, polstarky+1):
            c = round(i*kr); u.stoji(min((x for x in range(c-30, c+31) if bezpecno(u, x)), key=lambda x: abs(x-c)), 'C')
        return u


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
            if r[y][x] == 'c': stoj |= {(x+i, y) for i in range(3)}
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
            if r[y][x] in 'oyhXCZ' and not any(
                    (x+dx, y+dy) in videno and (dy < 6 or r[y+dy][x+dx] == 'S')
                    for dx in range(-2, 3) for dy in range(0, 11) if 0 <= x+dx < W and y+dy < TILE_H):
                p.append(f"'{r[y][x]}' na [{x},{y}] je nedosažitelné")
    return p


# ============================================================== úrovně
def uroven1():
    s = Stavba(24)
    s.louka(26, None).kopec(7, 18).louka(24, 'J').propasti(2, horni='c').kopec(10, 24, 6)
    s.vez(4).terasy(2, 2, 10, 'J').dul(38).rov(4).most(24).sjezd(8, 24)
    s.kopec(6, 17, 8, odmena='h').louka(22, 'R', 2, 'y').kopec(9, 26, 9, odmena='Z')
    s.nebe(150, 215, 6).louka(24, 'J', 1)
    return s.hotovo("Zahrada", "day", "Vyhřátý trávník, pět krtčích děr a jeden zvědavý trpaslík.|Drž směr a kočka se rozběhne.",
        "Milí doma,|trávník je měkký a žáby drzé.|Našla jsem díru do podzemí.|Vlezla jsem do ní. Samozřejmě.|Posílám tlapku.", 5)

def uroven2():
    s = Stavba(22)
    s.louka(26, 'J').most(24).kopec(9, 28, 6, odmena='Z').louka(24, 'R', 2, 'y').dul(40, 'Z')
    s.terasy(2, 2, 10, 'J', -1).propasti(2, horni='c').kopec(11, 30, 9, odmena='h').vez(4, 'y')
    s.most(30, 'h').sjezd(4, 24).kopec(10, 28, 6).terasy(3, 3, 9, 'J').vez(3, 'Z', 22)
    s.dol(8).louka(22, 'R').propasti(2, horni='V').kopec(7, 18, 7)
    s.nebe(255, 320, 6).louka(24, 'J')
    return s.hotovo("Tmavý les", "forest", "Houby jsou větší než kočka. Trní taky.|Pod kořeny vedou chodby o dvou patrech.",
        "Milí doma,|v lese je tma a voní šišky.|Někdo tu nechal rozsvíceno.|Slyšela jsem sovu. Ona mě ne.|Do trní fakt nešlapat.", 6)

def uroven3():
    s = Stavba(19)
    s.louka(26, 'R').dul(42, 'Z').propasti(2, horni='V', vrag='J').vez(4, 'y', 22).louka(24, 'J', 2, 'h')
    s.terasy(2, 3, 12, 'R').kopec(3, 18, 9, jeskyne=False).propasti(3, horni='M', ostrov=8).kopec(9, 28, 6, odmena='Z')
    s.sjezd(4, 28).most(24).terasy(4, 3, 11, 'J').dul(42, 'h').sjezd(8, 26).vez(5, 'Z', 24)
    s.kopec(10, 26, 5).propasti(2, horni='c', ostrov=8, vrag='R')
    s.nebe(270, 345, 6).louka(28, 'R', 1)
    return s.hotovo("Noční město", "city", "Neony, déšť a rybí bar, co nezavírá.|Díry v chodníku vedou do metra.",
        "Milí doma,|město nikdy nespí. Já ano.|V metru je sucho a krabice.|Rybí bar mě vyhodil. Dvakrát.|Jdu tam potřetí.", 7)

def uroven4():
    s = Stavba(24)
    s.louka(26, 'J', 2).terasy(3, 3, 11, 'R').most(24).kopec(4, 18, 10, jeskyne=False).vez(4, 'Z', 22)
    s.propasti(2, horni='c').kopec(10, 28, 7, odmena='y').louka(26, 'J', 2, 'h').terasy(1, 2, 8, None).dul(40)
    s.sjezd(6, 24).kopec(9, 26, 9, odmena='Z').propasti(3, horni='V', ostrov=8).vez(4, 'y', 22).most(24, 'h')
    s.terasy(3, 3, 10, 'J').sjezd(9, 24).kopec(7, 18, 7)
    s.nebe(215, 285, 6).louka(26, 'R', 2)
    return s.hotovo("Obývák", "room", "Podlaha je láva, gauč je hora.|Na kostky nešlapat, to zná každý.",
        "Milí doma,|jsem vlastně doma taky.|Vysavač mě sleduje. Já jeho.|Shodila jsem hrnek. Sám spadl.|Pod gaučem je jiný svět.", 7)

def uroven5():
    s = Stavba(28)
    s.louka(26, 'J').kopec(9, 24, 5).vez(4, 'y', 22).propasti(2, horni='M').terasy(3, 3, 10, 'R').dul(42)
    s.most(26).kopec(4, 18, 9, jeskyne=False).kopec(10, 30, 6, odmena='h').propasti(3, horni='c', ostrov=8).sjezd(6, 28)
    s.terasy(3, 3, 10, 'J').kopec(8, 24, 4, odmena='Z').vez(3, 'Z', 20).propasti(2, horni='V', vrag='J')
    s.terasy(1, 2, 10, 'R').kopec(2, 16, 6, jeskyne=False).most(24, 'h').sjezd(4, 24).terasy(3, 3, 10, 'J').louka(24, 'R', 1)
    s.nebe(200, 265, 7).louka(30, None, 1)
    return s.hotovo("Cesta ke hvězdám", "night", "Pořád dál, až tam, kde svítí krystaly.|Zvonečky je slyšet i potmě.",
        "Milí doma,|tady nahoře je ticho.|Hvězdy vypadají jako rybičky.|Počítala jsem je a usnula.|V dálce už voní cukroví.", 8)


def uroven6():
    s = Stavba(26)
    s.louka(28, None, 1).kopec(8, 24, 5).propasti(2, horni='M', ostrov=9).terasy(2, 3, 11, 'J').dul(42)
    s.vez(4, 'y', 22).sjezd(7, 28).kopec(10, 30, 6, odmena='h').most(26).louka(26, 'R', 2, 'y')
    s.propasti(3, horni='c', ostrov=9, vrag='J').kopec(9, 28, 5, odmena='Z').terasy(2, 3, 11, 'R').dul(42, 'h')
    s.sjezd(8, 28).vez(4, 'Z', 22).kopec(5, 18, 8, jeskyne=False).propasti(2, horni='V', ostrov=9).kopec(8, 24, 5, odmena='y')
    s.most(24, 'h').terasy(3, 3, 10, 'J').sjezd(9, 28)
    s.nebe(205, 280, 6).louka(32, None, 1)
    return s.hotovo("Vánoce", "xmas", "Sníh křupe, cukroví voní a kapr se dívá.|Pod stromečkem je největší krabice ze všech.",
        "Milí doma,|napadl sníh. Studí do tlapek.|Stromeček jsem neshodila. Zatím.|S kaprem jsme si jen povídali.|Čekám na vás v krabici.", 8)


# ============================================================== zápis
def js(u):
    radky = ",\n".join('  "%s"' % r.replace('\\', '\\\\').replace('"', '\\"') for r in u.radky())
    return ('{\n  name: "%s", theme: "%s",\n  hint: "%s",\n  pohled: "%s",\n  rows: [\n%s\n  ]\n}'
            % (u.jmeno, u.tema, u.napoveda, getattr(u, 'pohled', ''), radky))


UROVNE = [uroven1, uroven2, uroven3, uroven4, uroven5, uroven6]


def main():
    korenova = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    urovne = [f() for f in UROVNE]

    problemy = 0
    for u in urovne:
        p = zkontroluj(u)
        # rybičku, ke které se nedá dojít, radši vynechat; ostatní je chyba návrhu
        pryc = [m for m in re.findall(r"'o' na \[(\d+),(\d+)\] je nedos", "\n".join(p))]
        for x, y in pryc: u.m[int(y)][int(x)] = ' '
        if pryc: p = zkontroluj(u); print(f"   (vynechal jsem {len(pryc)} nedosažitelných rybiček)")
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
