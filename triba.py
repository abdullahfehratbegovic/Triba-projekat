from itertools import combinations, islice
from collections import defaultdict
from random import randint, shuffle, Random
import time
from math import cos, sin, pi, dist

VRIJEME_POTEZA = 0.3
BROJ_IGARA = 1000
seeded_rng = Random(42)
rng = Random(67)

class Prekid(Exception):
    pass


def bitovi(maska):
    while maska:
        b = maska & -maska
        yield b.bit_length() - 1
        maska ^= b

class Racunar:
    LIMIT = 3 * 10**10
    LIMIT_PAROVA = 3 * 10**12
    LIMIT_POTEZA = 2 * 10**4

    def __init__(self, igra, vrijeme=VRIJEME_POTEZA):
        self.igra = igra
        self.potezi = None
        self.konflikt = []
        self.memo = {}
        self.brojac = 0
        self.brojac_parova = 0
        self.rok = 0
        self.vrijeme = vrijeme
        self.razlog = ""

    def provjeriVrijeme(self):
        if time.monotonic() >= self.rok:
            raise Prekid

    def opseg(self, potez):
        a, b, c = map(self.igra.koordinate, potez)
        return dist(a, b) + dist(b, c) + dist(c, a)

    def smirenPotez(self, k=100, seed=seeded_rng):
        kandidati = (self.randomPotez(seed) for _ in range(k))
        return min((p for p in kandidati if p),
                   key=self.opseg, default=None)

    def validniPotezi(self):
        graf = self.igra.graf

        for a in graf:
            veci = {b for b in graf[a] if b > a}

            for b in veci:
                self.provjeriVrijeme()

                for c in veci & graf[b]:
                    if c > b and not self.igra.kolinearne(a, b, c):
                        yield a, b, c

    def nadjiPresjeke(self, potezi):
        self.brojac_parova = 0
        duzi = {d for p in potezi for d in combinations(p, 2)}
        presjeci = []
        for d, e in combinations(duzi, 2):
            self.provjeriVrijeme()
            self.brojac_parova += 1
            if self.brojac_parova > self.LIMIT_PAROVA:
                raise Prekid
            if self.igra.imajuZajednicku(*d, *e):
                presjeci.append((d, e))
        return presjeci

    # Napomena: prije smo gledali svaki par koristenja duzi u potezima (ima ih oko 1e15)
    # te smo gledali imaju li zajednicku d i e, te ako da onda pogadjaju 1 drugom poteze

    def izracunajKonflikte(self, potezi, presjeci):
        koristi = defaultdict(int)
        for i, p in enumerate(potezi):
            self.provjeriVrijeme()
            for d in combinations(p, 2):
                koristi[d] |= 1 << i

        pogadja = dict(koristi)
        for d, e in presjeci:
            pogadja[d] |= koristi[e]
            pogadja[e] |= koristi[d]

        return [pogadja[a, b] | pogadja[a, c] | pogadja[b, c]
                for a, b, c in potezi]

    def pripremi(self):
        svi = list(self.validniPotezi())
        potezi = list(islice(svi, self.LIMIT_POTEZA + 1))

        self.potezi = list(svi)
        self.konflikt = []
        if len(potezi) > self.LIMIT_POTEZA:
            raise Prekid

        presjeci = self.nadjiPresjeke(potezi)
        konflikt = self.izracunajKonflikte(potezi, presjeci)

        red = sorted(range(len(potezi)),
                     key=lambda i: -bin(konflikt[i]).count("1"))
        self.potezi = [potezi[i] for i in red]
        self.konflikt = self.izracunajKonflikte(self.potezi, presjeci)

    def pobjeda(self, maska):
        if maska in self.memo:
            return self.memo[maska]
        if self.brojac >= self.LIMIT:
            raise Prekid
        self.brojac += 1

        self.provjeriVrijeme()

        rezultat = any(
            not self.pobjeda(maska & ~self.konflikt[i])
            for i in bitovi(maska)
        )
        self.memo[maska] = rezultat
        return rezultat

    def randomPotez(self, seed=rng):
        graf = self.igra.graf
        tacke = [t for t, ok in enumerate(self.igra.dostupne) if ok]
        seed.shuffle(tacke)

        for a in tacke:
            susjedi = list(graf[a])
            seed.shuffle(susjedi)

            for b in susjedi:
                trece = [c for c in graf[a] & graf[b]
                         if not self.igra.kolinearne(a, b, c)]
                if trece:
                    return a, b, trece[seed.randint(0, len(trece) - 1)]

        return None

    def najboljiPotez(self):
        self.rok = time.monotonic() + self.vrijeme
        
        if not self.konflikt:
            try:
                self.pripremi()
            except Prekid:
                """return self.potezi[len(self.potezi)-1] if self.potezi else"""
                self.razlog = "Prekinuta priprema: smiren potez"
                return self.smirenPotez()

        maska = 0
        for i, p in enumerate(self.potezi):
            if self.igra.jeValidan(*p):
                maska |= 1 << i

        legalni = list(bitovi(maska))
        self.brojac = 0
        for k, i in enumerate(legalni):
            try:
                if not self.pobjeda(maska & ~self.konflikt[i]):
                    self.razlog = "Imam strat"
                    return self.potezi[i]
            except Prekid:
                self.razlog = f"Prekinuta pretraga nakon {k}/{len(legalni)} provjerenih: swindling"
                return self.potezi[legalni[len(legalni)-1]]
        self.razlog = "Protivnik ima strat: swindling"
        return self.potezi[legalni[len(legalni)-1]] if maska else self.randomPotez()

def pravougaonik(m, n, izbacene=()):
    return [(r, c) for r in range(m) for c in range(n) if (r, c) not in izbacene]

def piramida(n):
    return [(r, c) for r in range(n) for c in range(r + 1)]

def kruznice(k, po_kruznici):
    return [(r * cos(2*pi*i / po_kruznici), r * sin(2*pi*i / po_kruznici))
            for r in range(1, k + 1) for i in range(po_kruznici)]

def rasuto(broj, stranica, razmak=1.0, seed=None):
    rng, tacke = Random(seed), []
    for _ in range(100 * broj):
        p = (rng.uniform(0, stranica), rng.uniform(0, stranica))
        if all(dist(p, q) >= razmak for q in tacke):
            tacke.append(p)
            if len(tacke) == broj:
                return tacke
    raise ValueError("Ne mogu smjestiti toliko tacaka!")

class Triba:
    def __init__(self, tacke, oblik="pravougaonik"):
        self.tacke = list(tacke)
        self.oblik = oblik
        self.igrac = 'A'
        N = len(self.tacke)
        self.graf = {i: set(range(N)) - {i} for i in range(N)}
        self.dostupne = [True] * N
        self.ocisti()

    def koordinate(self, tacka):
        return self.tacke[tacka]


    def indeks(self, red, kolona):
        return red * self.n + kolona


    def orijentacija(self, a, b, c):
        vrijednost = (
            (b[1] - a[1]) * (c[0] - a[0])
            - (b[0] - a[0]) * (c[1] - a[1])
        )

        if self.oblik == "pravougaonik":
            if vrijednost == 0:
                return 0
            return 1 if vrijednost > 0 else -1
        else:
            if abs(vrijednost) < 1e-9:
                return 0
            return 1 if vrijednost > 0 else -1


    def na_segmentu(self, a, b, p):
        if self.oblik == "pravougaonik":
            return (
                min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
                and
                min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
            )
        else:
            return (
                min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9
                and
                min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9
            )

    def kolinearne(self, a, b, c):
        return self.orijentacija(
            self.koordinate(a),
            self.koordinate(b),
            self.koordinate(c)
        ) == 0


    def imajuZajednicku(self, a, b, c, d):
        """
        Provjerava sijeku li se duzi AB i CD,
        ukljucujuci dodirivanje krajnjih tacaka.
        """

        a = self.koordinate(a)
        b = self.koordinate(b)
        c = self.koordinate(c)
        d = self.koordinate(d)

        o1 = self.orijentacija(a, b, c)
        o2 = self.orijentacija(a, b, d)
        o3 = self.orijentacija(c, d, a)
        o4 = self.orijentacija(c, d, b)

        if o1 == 0 and self.na_segmentu(a, b, c):
            return True

        if o2 == 0 and self.na_segmentu(a, b, d):
            return True

        if o3 == 0 and self.na_segmentu(c, d, a):
            return True

        if o4 == 0 and self.na_segmentu(c, d, b):
            return True

        return o1 != o2 and o3 != o4


    def jeValidan(self, a, b, c):
        """
        Provjerava jesu li tri tacke validan potez.
        """

        if len({a, b, c}) != 3:
            return False

        if not all(
            0 <= t < len(self.dostupne) and self.dostupne[t]
            for t in (a, b, c)
        ):
            return False

        if not (
            b in self.graf[a]
            and c in self.graf[a]
            and c in self.graf[b]
        ):
            return False

        return not self.kolinearne(a, b, c)


    def odigraj(self, a, b, c):
        """
        Odigrava trougao ABC:
        - uklanja sve duzi koje se sijeku s njegovim stranicama;
        - deaktivira njegove vrhove;
        - cisti graf;
        - mijenja igraca.
        """
        if not self.jeValidan(a, b, c):
            raise ValueError(f"Nevalidan potez!")
        
        stranice = [
            (a, b),
            (b, c),
            (c, a)
        ]

        # Prikupljamo sve grane koje treba ukloniti.
        za_brisanje = []

        for u in self.graf:
            for v in self.graf[u]:

                if u >= v:
                    continue

                for x, y in stranice:
                    if self.imajuZajednicku(u, v, x, y):
                        za_brisanje.append((u, v))
                        break

        # Uklanjamo grane iz oba smjera.
        for u, v in za_brisanje:
            self.graf[u].remove(v)
            self.graf[v].remove(u)

        # Deaktiviramo vrhove upravo odigranog trougla.
        for t in (a, b, c):

            for susjed in self.graf[t]:
                self.graf[susjed].remove(t)

            self.graf[t].clear()
            self.dostupne[t] = False

        self.ocisti()

        #print("Komponente:", [g.tacke for g in self.skupovi])

        self.igrac = 'B' if self.igrac == 'A' else 'A'


    def ocisti(self):

        """
        Uklanja sve tacke za koje ne postoji validan trougao
        kojem bi ta tacka bila jedan od vrhova.

        Ponavlja postupak dok vise nema takvih tacaka.
        """

        while True:

            za_uklanjanje = []

            for t in range(len(self.dostupne)):

                if not self.dostupne[t]:
                    continue

                susjedi = list(self.graf[t])

                postoji_validan = False

                for i in range(len(susjedi)):
                    for j in range(i + 1, len(susjedi)):

                        a = susjedi[i]
                        b = susjedi[j]

                        if self.jeValidan(t, a, b):
                            postoji_validan = True
                            break

                    if postoji_validan:
                        break

                if not postoji_validan:
                    za_uklanjanje.append(t)

            if not za_uklanjanje:
                break

            for t in za_uklanjanje:

                for susjed in self.graf[t]:
                    self.graf[susjed].remove(t)

                self.graf[t].clear()
                self.dostupne[t] = False

    def jeKraj(self):
        return not any(self.dostupne)


# ==================================================
# TERMINALSKI INTERFEJS
# ==================================================

def prikazi(igra):
    indeksi = {p: i for i, p in enumerate(igra.tacke)}
    redovi = 1 + max(r for r, k in igra.tacke)
    kolone = 1 + max(k for r, k in igra.tacke)

    print("\nTrenutno stanje:")
    for r in range(redovi):
        linija = []
        for k in range(kolone):
            t = indeksi.get((r, k))
            if t is None:                 # izbacena na pocetku
                linija.append("   ")
            elif igra.dostupne[t]:
                linija.append(f"{t + 1:3}")
            else:
                linija.append("  X")
        print(" ".join(linija))

    print(f"\nNa redu je igrac {igra.igrac}")

def izbor(poruka, opcije):
    while True:
        unos = input(poruka).strip()
        if unos in opcije:
            return unos
        print("Neispravan izbor!")

def odigrajPartiju(m, n, ai):
    """Jedna partija AI vs random. ai je 'A' (igra prvi) ili 'B'."""
    igra = Triba(pravougaonik(m, n))
    racunar = Racunar(igra)
    random_igrac = Racunar(igra)
    potezi = []

    while not igra.jeKraj():
        igrac = igra.igrac

        if igrac == ai:
            tip, potez = "AI", racunar.najboljiPotez()
        else:
            tip, potez = "random", random_igrac.randomPotez()

        if potez is None:
            break

        igra.odigraj(*potez)
        a, b, c = (t + 1 for t in potez)
        red = f"{len(potezi) + 1:3}. {igrac} ({tip}): {a} {b} {c}"
        if tip == "AI":
            red += f"  [{racunar.razlog}]"
        potezi.append(red)

    porazAI = igra.igrac == ai      # gubi onaj ko je na potezu, a nema ga
    return potezi, porazAI


def zapisi(putanja, m, n, partije, porazi):
    with open(putanja, "w", encoding="utf-8") as f:
        f.write(f"Tabla: {m}x{n}\n")
        f.write(f"Odigrano partija: {len(partije)}\n")
        f.write(f"Porazi AI igraca: {len(porazi)}\n")
        f.write(f"Izgubljene partije: {', '.join(map(str, porazi)) or '-'}\n\n")
        f.write("\n\n".join(partije) + "\n")


def simulirajVise(m, n):
    putanja = f"simulacije_{m}x{n}.txt"
    partije, porazi = [], []

    for broj in range(1, BROJ_IGARA + 1):
        ai = "A" if broj <= BROJ_IGARA // 2 else "B"
        potezi, porazAI = odigrajPartiju(m, n, ai)

        if porazAI:
            porazi.append(broj)

        rezultat = "PORAZ" if porazAI else "POBJEDA"
        zaglavlje = f"--- Partija {broj} | AI je igrac {ai} | AI: {rezultat} ---"
        partije.append("\n".join([zaglavlje] + potezi))

        print(f"Partija {broj}/{BROJ_IGARA}: {rezultat}", flush=True)

        if broj % 10 == 0 or broj == BROJ_IGARA:
            zapisi(putanja, m, n, partije, porazi)

    print(f"Gotovo. Porazi: {len(porazi)}. Zapis: {putanja}")

def simulacija():

    print("=== TRIBA ===")

    m = int(input("Broj redova: "))
    n = int(input("Broj kolona: "))

    if m < 1 or n < 1:
        print("Dimenzije moraju biti pozitivne!")
        return

    modovi = {
        "1": ("covjek", "covjek"),
        "2": ("covjek", "racunar"),
        "3": ("racunar", "racunar"),
    }

    print("\n1) covjek vs covjek\n2) covjek vs ai\n3) ai vs ai"
          "\n4) simulacija: ai vs random")
    mod = izbor("Mod: ", ("1", "2", "3", "4"))

    if mod == "4":
        simulirajVise(m, n)
        return

    prvi, drugi = modovi[mod]
    if mod == "2":
        print("\n1) covjek igra prvi\n2) ai igra prvi")
        if izbor("Izbor: ", ("1", "2")) == "2":
            prvi, drugi = drugi, prvi

    igraci = {"A": prvi, "B": drugi}
    igra = Triba(pravougaonik(m, n))
    racunar = Racunar(igra, 1.0)

    while not igra.jeKraj():

        prikazi(igra)

        if igraci[igra.igrac] == "covjek":
            unos = input("Unesi tri indeksa (ili q za izlaz): ")

            if unos.lower() == "q":
                break

            try:
                # Pretvaramo indekse iz 1-based u 0-based.
                a, b, c = (int(x) - 1 for x in unos.split())
                igra.odigraj(a, b, c)
            except (ValueError, IndexError):
                print("Neispravan unos ili nevalidan potez!")

        else:
            a, b, c = racunar.najboljiPotez()
            print("beep boop", a + 1, b + 1, c + 1)
            print("Razlog:", racunar.razlog)
            igra.odigraj(a, b, c)

    if igra.jeKraj():
        print(f"\nIgra je zavrsena! Pobjednik je {'A' if igra.igrac == 'B' else 'B'}.")

if __name__ == "__main__":
    simulacija()