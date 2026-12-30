import sys
from concurrent.futures import ThreadPoolExecutor
from math import sqrt

import pygame

from triba import Triba, Racunar, pravougaonik, piramida, kruznice, rasuto

SIRINA, VISINA, PANEL = 1000, 700, 300
TABLA = pygame.Rect(PANEL, 60, SIRINA - PANEL, VISINA - 60)
BOJE = {"A": (220, 70, 60), "B": (50, 110, 220)}
MODOVI = {
    "covjek vs covjek": ("covjek", "covjek"),
    "covjek vs AI": ("covjek", "racunar"),
    "AI vs AI": ("racunar", "racunar"),
}
# oblik: (funkcija, [[naziv, pocetno, min, max, korak], ...])
OBLICI = {
    "pravougaonik": (pravougaonik, [["m", 6, 1, 20, 1], ["n", 6, 1, 20, 1]]),
    "piramida": (piramida, [["redova", 7, 2, 20, 1]]),
    "kruznice": (kruznice, [["kruznica", 3, 1, 8, 1],
                            ["po kruznici", 8, 3, 24, 1]]),
    "rasuto": (rasuto, [["broj", 40, 3, 150, 1], ["stranica", 10, 2, 30, 1],
                        ["razmak", 1.0, 0.2, 3.0, 0.2],
                        ["seed", 1, 0, 999, 1]]),
}


def pozicije(tacke, oblik):
    """Koordinate tacaka u pikselima."""
    if oblik == "piramida":
        sirove = [(k - r / 2, r * sqrt(3) / 2) for r, k in tacke]
    else:
        sirove = [(k, r) for r, k in tacke]
    if not sirove:
        return []
    xs, ys = zip(*sirove)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    s = min((TABLA.w - 80) / (w or 1), (TABLA.h - 80) / (h or 1))
    x0 = TABLA.centerx - s * (min(xs) + w / 2)
    y0 = TABLA.centery - s * (min(ys) + h / 2)
    return [(x0 + s * x, y0 + s * y) for x, y in sirove]


def poluprecnik(poz):
    if len(poz) < 2:
        return 10
    prva = pygame.math.Vector2(poz[0])
    return max(3, min(10, int(min(prva.distance_to(q) for q in poz[1:]) / 4)))


def najbliza(poz, gdje):
    """Indeks tacke na koju je kliknuto, ili None."""
    m = pygame.math.Vector2(gdje)
    if not poz:
        return None
    t = min(range(len(poz)), key=lambda i: m.distance_to(poz[i]))
    return t if m.distance_to(poz[t]) <= 2 * poluprecnik(poz) else None


class Meni:
    def __init__(self):
        self.mod = "covjek vs AI"
        self.covjekPrvi = True
        self.oblik = "pravougaonik"
        self.vrijeme = 1.0
        self.dugmad = []             # (pravougaonik, akcija)
        self.partija = None          # postaje Partija klikom na START
        self.napravi()

    def napravi(self):
        """Nove tacke nakon promjene oblika ili parametra."""
        funkcija, parametri = OBLICI[self.oblik]
        self.izbacene = set()
        self.greska = ""
        try:
            self.tacke = funkcija(*(p[1] for p in parametri))
        except ValueError as e:
            self.tacke, self.greska = [], str(e)
        self.poz = pozicije(self.tacke, self.oblik)

    def promijeni(self, p, smjer):
        p[1] = round(min(p[3], max(p[2], p[1] + smjer * p[4])), 1)
        self.napravi()

    def postavi(self, ime, vrijednost):
        setattr(self, ime, vrijednost)
        if ime == "oblik":
            self.napravi()

    def start(self):
        preostale = [i for i in range(len(self.tacke)) if i not in self.izbacene]
        igraci = MODOVI[self.mod]
        if self.mod == "covjek vs AI" and not self.covjekPrvi:
            igraci = igraci[::-1]
        self.partija = Partija([self.tacke[i] for i in preostale],
                               [self.poz[i] for i in preostale],
                               self.oblik, igraci, self.vrijeme)

    def klik(self, gdje):
        for r, akcija in self.dugmad:
            if r.collidepoint(gdje):
                akcija()
                return
        t = najbliza(self.poz, gdje)
        if t is not None:
            self.izbacene ^= {t}     # ponovni klik vraca tacku

    def dugme(self, ekran, font, tekst, r, akcija, aktivno=False):
        r = pygame.Rect(r)
        pygame.draw.rect(ekran, (60, 60, 60) if aktivno else (225, 225, 220),
                         r, border_radius=5)
        slika = font.render(tekst, True,
                            (255, 255, 255) if aktivno else (20, 20, 20))
        ekran.blit(slika, slika.get_rect(center=r.center))
        self.dugmad.append((r, akcija))

    def crtaj(self, ekran, font):
        self.dugmad = []
        y = 12
        for ime in MODOVI:
            self.dugme(ekran, font, ime, (15, y, 270, 30),
                       lambda i=ime: self.postavi("mod", i), ime == self.mod)
            y += 34
        if self.mod == "covjek vs AI":
            prvi = "covjek" if self.covjekPrvi else "AI"
            self.dugme(ekran, font, f"Prvi igra: {prvi}", (15, y, 270, 30),
                       lambda: self.postavi("covjekPrvi", not self.covjekPrvi))
        y += 48
        for i, ime in enumerate(OBLICI):
            self.dugme(ekran, font, ime,
                       (15 + i % 2 * 137, y + i // 2 * 34, 133, 30),
                       lambda i=ime: self.postavi("oblik", i),
                       ime == self.oblik)
        y += 82

        for p in OBLICI[self.oblik][1]:
            self.red(ekran, font, f"{p[0]}: {p[1]}", y,
                     lambda p=p: self.promijeni(p, -1),
                     lambda p=p: self.promijeni(p, 1))
            y += 34
        if self.mod != "covjek vs covjek":
            def vr(d):
                self.vrijeme = round(min(30, max(0.2, self.vrijeme + d)), 1)
            self.red(ekran, font, f"AI vrijeme: {self.vrijeme} s", y + 10,
                     lambda: vr(-0.2), lambda: vr(0.2))

        self.dugme(ekran, font, "START", (15, VISINA - 55, 270, 40), self.start)

        r = poluprecnik(self.poz)
        for t, xy in enumerate(self.poz):
            if t in self.izbacene:
                pygame.draw.circle(ekran, (200, 60, 60), xy, r, 2)
            else:
                pygame.draw.circle(ekran, (40, 40, 40), xy, r)
        tekst = self.greska or "Klik na tacku je izbacuje ili vraca."
        ekran.blit(font.render(tekst, True, (90, 90, 90)), (PANEL + 15, 15))

    def red(self, ekran, font, tekst, y, manje, vise):
        self.dugme(ekran, font, "-", (15, y, 40, 30), manje)
        slika = font.render(tekst, True, (20, 20, 20))
        ekran.blit(slika, slika.get_rect(center=(150, y + 15)))
        self.dugme(ekran, font, "+", (245, y, 40, 30), vise)


class Partija:
    def __init__(self, tacke, poz, oblik, igraci, vrijeme):
        self.igra = Triba(tacke, oblik)
        self.poz = poz
        self.racunar = Racunar(self.igra, vrijeme)
        self.igraci = dict(zip("AB", igraci))
        self.trouglovi = []          # (potez, igrac, razlog)
        self.historija = [self.igra.dostupne[:]]   # tacke nakon svakog poteza
        self.pregled = None          # None = uzivo, inace broj poteza
        self.izbor = []
        self.poruka = ""

    def tip(self):
        return self.igraci[self.igra.igrac]

    def odigraj(self, potez, razlog=""):
        igrac = self.igra.igrac
        self.igra.odigraj(*potez)
        self.historija.append(self.igra.dostupne[:])
        self.trouglovi.append((potez, igrac, razlog))

    def listaj(self, tipka):
        ukupno = len(self.trouglovi)
        k = ukupno if self.pregled is None else self.pregled
        k = {pygame.K_LEFT: k - 1, pygame.K_RIGHT: k + 1,
             pygame.K_HOME: 0, pygame.K_END: ukupno}[tipka]
        k = max(0, k)
        self.pregled = None if k >= ukupno else k
        self.izbor = []

    def potezBota(self):
        potez = self.racunar.najboljiPotez()
        self.poruka = f"AI ({self.igra.igrac}): {self.racunar.razlog}"
        self.odigraj(potez, self.racunar.razlog)

    def klik(self, t):
        if not self.igra.dostupne[t]:
            return
        if t in self.izbor:
            self.izbor.remove(t)
            return
        self.izbor.append(t)
        self.poruka = ""
        if len(self.izbor) == 3:
            if self.igra.jeValidan(*self.izbor):
                self.odigraj(tuple(self.izbor))
            else:
                self.poruka = "Nevalidan potez!"
            self.izbor = []

    def crtaj(self, ekran, font, razmislja):
        uzivo = self.pregled is None
        k = len(self.trouglovi) if uzivo else self.pregled
        for i, (potez, igrac, _) in enumerate(self.trouglovi[:k]):
            pygame.draw.polygon(ekran, BOJE[igrac],
                                [self.poz[t] for t in potez],
                                6 if i == k - 1 else 3)   # zadnji je deblji
        r = poluprecnik(self.poz)
        for t, xy in enumerate(self.poz):
            if t in self.izbor:
                boja = (240, 170, 0)
            elif self.historija[k][t]:
                boja = (40, 40, 40)
            else:
                boja = (200, 200, 200)
            pygame.draw.circle(ekran, boja, xy, r)

        poruka = self.poruka
        if not uzivo:
            tekst = f"Pregled: potez {k}/{len(self.trouglovi)}"
            poruka = ""
            if k:
                _, igrac, razlog = self.trouglovi[k - 1]
                poruka = f"{igrac} ({self.igraci[igrac]})  {razlog}"
        elif self.igra.jeKraj() and not razmislja:
            pobjednik = "B" if self.igra.igrac == "A" else "A"
            tekst = f"Kraj! Pobjednik je {pobjednik}."
        else:
            tekst = f"Na potezu: {self.igra.igrac} ({self.tip()})"
            if razmislja:
                tekst += " razmislja..."
        redovi = [(tekst, 15, 15), (poruka, PANEL + 15, 15),
                  ("Lijevo/desno  potez po potez", 15, 60),
                  ("Home/End  pocetak / uzivo", 15, 90),
                  ("R  ista tabla ponovo", 15, 120), ("M  meni", 15, 150)]
        for s, x, y in redovi:
            ekran.blit(font.render(s, True, (20, 20, 20)), (x, y))


def main():
    pygame.init()
    ekran = pygame.display.set_mode((SIRINA, VISINA))
    pygame.display.set_caption("Triba")
    font = pygame.font.SysFont(None, 26)
    sat = pygame.time.Clock()
    radnik = ThreadPoolExecutor(max_workers=1)
    meni = Meni()
    posao, zadnji = None, 0

    while True:
        sada = pygame.time.get_ticks()
        p = meni.partija

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                radnik.shutdown(wait=False)
                pygame.quit()
                sys.exit()
            lijevi = e.type == pygame.MOUSEBUTTONDOWN and e.button == 1
            if meni.partija is None:
                if lijevi:
                    meni.klik(e.pos)
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_m, pygame.K_r):
                if e.key == pygame.K_m:
                    meni.partija = None
                else:
                    meni.start()
                posao, zadnji = None, sada     # stari proracun zanemarujemo
            elif e.type == pygame.KEYDOWN and e.key in (
                    pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
                meni.partija.listaj(e.key)
                zadnji = sada
            elif (lijevi and not posao and meni.partija.tip() == "covjek"
                  and meni.partija.pregled is None
                  and not meni.partija.igra.jeKraj()):
                t = najbliza(meni.partija.poz, e.pos)
                if t is not None:
                    meni.partija.klik(t)
                    zadnji = sada

        p = meni.partija
        if posao and posao.done():
            posao.result()                     # prijavi gresku ako je bilo
            posao, zadnji = None, sada

        ekran.fill((250, 250, 248))
        if p is None:
            meni.crtaj(ekran, font)
        else:
            if (not posao and p.pregled is None and p.tip() == "racunar" and not p.igra.jeKraj()
                    and sada - zadnji > 400):
                posao = radnik.submit(p.potezBota)
            p.crtaj(ekran, font, posao is not None)
        pygame.display.flip()
        sat.tick(30)


if __name__ == "__main__":
    main()