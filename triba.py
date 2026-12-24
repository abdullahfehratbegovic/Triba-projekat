from collections import deque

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

        # Lista nezavisnih skupova (klasa Skup).
        self.skupovi = [set(range(broj_tacaka))]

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
            raise ValueError("Nevalidan potez!")

        stari_skup = next(s for s in self.skupovi if a in s)
        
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

        self.azurirajSkupove(stari_skup)

        #print("Komponente:", self.skupovi)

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

    def komponente(self, tacke):
        neobidjene = {t for t in tacke if self.dostupne[t]}
        komponente = []

        while neobidjene:
            pocetna = neobidjene.pop()
            komponenta = {pocetna}
            red = deque([pocetna])

            while red:
                u = red.popleft()

                for v in self.graf[u]:
                    if v in neobidjene:
                        neobidjene.remove(v)
                        komponenta.add(v)
                        red.append(v)

            komponente.append(komponenta)

        return komponente

    def azurirajSkupove(self, stari_skup):
        self.skupovi.remove(stari_skup)
        nove_komponente = self.komponente(stari_skup)
        self.skupovi.extend(nove_komponente)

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


def simulacija():

    print("=== TRIBA ===")

    m = int(input("Broj redova: "))
    n = int(input("Broj kolona: "))

    if m < 1 or n < 1:
        print("Dimenzije moraju biti pozitivne!")
        return

    igra = Triba(m, n)

    while not igra.jeKraj():

        prikazi(igra)

        try:
            unos = input(
                "Unesi tri indeksa (ili q za izlaz): "
            )

            if unos.lower() == "q":
                break

            a, b, c = map(int, unos.split())

            # Pretvaramo indekse iz 1-based u 0-based.
            a -= 1
            b -= 1
            c -= 1

            igra.odigraj(a, b, c)

        except (ValueError, IndexError):
            print("Neispravan unos ili nevalidan potez!")
            continue

    if igra.jeKraj():
        print(f"\nIgra je zavrsena! Pobjednik je {igra.igrac}.")


if __name__ == "__main__":
    simulacija()