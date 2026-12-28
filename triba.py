from itertools import combinations, islice
from functools import cached_property
from collections import defaultdict
from random import randint, shuffle
import time

VRIJEME_POTEZA = 0.02
BROJ_IGARA = 1000

class Skup:
    """Nepromjenjivo stanje: skup trouglova koji se jos mogu odigrati."""

    def __init__(self, potezi):
        self.potezi = frozenset(potezi)   # ujedno i kljuc za memoizaciju

    @classmethod
    def iz_igre(cls, igra, tacke):
        return cls(
            p for p in combinations(sorted(tacke), 3)
            if igra.jeValidan(*p)
        )

    @property
    def tacke(self):
        return {t for p in self.potezi for t in p}

    @cached_property
    def duzi(self):
        return {d for p in self.potezi for d in combinations(p, 2)}

    def odigraj(self, igra, potez):
        """Vraca novi Skup, a stari i igru ne mijenja."""
        stranice = list(combinations(potez, 2))

        # svaku duz provjeravamo samo jednom
        unistene = {
            d for d in self.duzi
            if any(igra.imajuZajednicku(*d, *s) for s in stranice)
        }

        return Skup(
            p for p in self.potezi
            if unistene.isdisjoint(combinations(p, 2))
        )

class Prekid(Exception):
    pass


def bitovi(maska):
    while maska:
        b = maska & -maska
        yield b.bit_length() - 1
        maska ^= b

class Racunar:
    LIMIT = 3 * 10**6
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

    def provjeriVrijeme(self):
        if time.monotonic() >= self.rok:
            raise Prekid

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

    def randomPotez(self):
        graf = self.igra.graf
        tacke = [t for t, ok in enumerate(self.igra.dostupne) if ok]
        shuffle(tacke)

        for a in tacke:
            susjedi = list(graf[a])
            shuffle(susjedi)

            for b in susjedi:
                trece = [c for c in graf[a] & graf[b]
                         if not self.igra.kolinearne(a, b, c)]
                if trece:
                    return a, b, trece[randint(0, len(trece) - 1)]

        return None

    def najboljiPotez(self):
        self.rok = time.monotonic() + self.vrijeme
        
        if not self.konflikt:
            try:
                self.pripremi()
            except Prekid:
                return self.potezi[randint(0, len(self.potezi)-1)] if self.potezi else self.randomPotez()

        maska = 0
        for i, p in enumerate(self.potezi):
            if self.igra.jeValidan(*p):
                maska |= 1 << i

        legalni = list(bitovi(maska))
        self.brojac = 0
        for k, i in enumerate(legalni):
            try:
                if not self.pobjeda(maska & ~self.konflikt[i]):
                    return self.potezi[i]
            except Prekid:
                return self.potezi[legalni[randint(k, len(legalni)-1)]]

        return self.potezi[legalni[randint(0, len(legalni)-1)]] if maska else self.randomPotez()

class Triba:
    def __init__(self, m, n):
        self.m = m
        self.n = n

        self.igrac = 'A'

        broj_tacaka = m * n

        # Graf je reprezentovan rjecnikom skupova susjeda.
        self.graf = {
            i: set(range(broj_tacaka)) - {i}
            for i in range(broj_tacaka)
        }

        # True ako je tacka dostupna, False inace.
        self.dostupne = [True] * broj_tacaka

    def koordinate(self, tacka):
        return divmod(tacka, self.n)


    def indeks(self, red, kolona):
        return red * self.n + kolona


    @staticmethod
    def orijentacija(a, b, c):
        vrijednost = (
            (b[1] - a[1]) * (c[0] - a[0])
            - (b[0] - a[0]) * (c[1] - a[1])
        )

        if vrijednost == 0:
            return 0

        return 1 if vrijednost > 0 else -1


    @staticmethod
    def na_segmentu(a, b, p):
        return (
            min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and
            min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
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
            raise ValueError(f"Nevalidan potez! {a, b, c}")
        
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
    print("\nTrenutno stanje:")

    for red in range(igra.m):
        linija = []

        for kolona in range(igra.n):
            t = igra.indeks(red, kolona)

            if igra.dostupne[t]:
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
    igra = Triba(m, n)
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
        potezi.append(f"{len(potezi) + 1:3}. {igrac} ({tip}): {a} {b} {c}")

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
        "1": ("covjek", "random"),
        "2": ("racunar", "random"),
        "3": ("covjek", "racunar"),
    }

    print("\n1) covjek vs random\n2) racunar vs random\n3) covjek vs racunar"
          "\n4) simulacija: racunar vs random")
    mod = izbor("Mod: ", ("1", "2", "3", "4"))

    if mod == "4":
        simulirajVise(m, n)
        return

    prvi, drugi = modovi[mod]

    print(f"\n1) {prvi} igra prvi\n2) {drugi} igra prvi")
    if izbor("Izbor: ", ("1", "2")) == "2":
        prvi, drugi = drugi, prvi

    igraci = {"A": prvi, "B": drugi}

    igra = Triba(m, n)
    racunar = Racunar(igra)
    random_igrac = Racunar(igra)

    while not igra.jeKraj():

        prikazi(igra)
        tip = igraci[igra.igrac]

        if tip == "covjek":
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
            if tip == "racunar":
                a, b, c = racunar.najboljiPotez()
            else:
                a, b, c = random_igrac.randomPotez()

            print("beep boop", a + 1, b + 1, c + 1)
            igra.odigraj(a, b, c)

    if igra.jeKraj():
        print(f"\nIgra je zavrsena! Pobjednik je {'A' if igra.igrac == 'B' else 'B'}.")

if __name__ == "__main__":
    simulacija()