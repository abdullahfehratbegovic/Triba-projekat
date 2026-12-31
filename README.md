# TRIBA – Igra trouglova

TRIBA je implementacija apstraktne strateške igre za dva igrača. Igra se odvija na skupu tačaka raspoređenih u različite oblike, a cilj je odigrati posljednji legalan potez.

Projekat sadrži:

- implementaciju pravila igre i AI protivnika;
    
- grafički interfejs izrađen pomoću biblioteke Pygame;
    
- terminalski interfejs;
    
- mogućnost simuliranja velikog broja partija protiv nasumičnog protivnika.
    

## 1. Pravila igre

Igrači se naizmjenično smjenjuju u odabiru tri različite tačke i povezivanju tih tačaka u trougao.

Potez je legalan ako:

- sve tri odabrane tačke još uvijek su dostupne;
    
- između svaka dva odabrana vrha postoji dozvoljena veza;
    
- odabrane tačke nisu kolinearne.
    

Nijedna stranica novog trougla ne smije presijecati niti dodirivati stranice ranije nacrtanih trouglova. Nakon odigranog poteza, njegove tri vršne tačke postaju nedostupne, a uklanjaju se i sve veze koje se sijeku s novim trouglom.

Igra završava kada više nije moguće odigrati legalan potez. Pobjednik je igrač koji je odigrao posljednji potez.

## 2. Instalacija i pokretanje

Potrebno je imati instaliran Python 3 i biblioteku Pygame.

Instalacija biblioteke:

```
pip install pygame
```

Datoteke `triba.py` i `gui.py` trebaju se nalaziti u istom direktoriju.

Za pokretanje grafičkog interfejsa:

```
python gui.py
```

Za pokretanje terminalskog interfejsa:

```
python triba.py
```

## 3. Grafički interfejs

Grafički interfejs omogućava igranje kroz prozor aplikacije, bez potrebe za unosom indeksa tačaka u terminal.

### Izbor načina igranja

Dostupna su tri načina:

- **Čovjek vs čovjek** – oba igrača igraju ručno.
    
- **Čovjek vs AI** – igra protiv računara, uz mogućnost izbora ko igra prvi.
    
- **AI vs AI** – dva računarska protivnika igraju jedan protiv drugog.
    

### Izbor oblika table

Dostupna su četiri oblika:

- **Pravougaonik** – pravougaona mreža tačaka, s podesivim brojem redova i kolona.
    
- **Piramida** – trokutasti raspored tačaka.
    
- **Kružnice** – koncentrični kružni raspored tačaka.
    
- **Rasuto** – nasumično raspoređene tačke unutar kvadratnog prostora, uz mogućnost podešavanja početnog sjemena (_seed_).
    

Parametri svakog oblika mogu se mijenjati pomoću dugmadi `+` i `-`.

Prije početka partije moguće je klikom na pojedinačne tačke ukloniti ih s table. Ponovnim klikom tačka se vraća.

### Tok igre

U ljudskim potezima potrebno je kliknuti na tri dostupne tačke. Ako odabrane tačke ne predstavljaju legalan potez, prikazuje se odgovarajuća poruka.

AI samostalno bira i odigrava poteze. Vrijeme koje mu je dozvoljeno za razmatranje jednog poteza može se podesiti prije početka partije.

### Kontrole tokom partije

|Kontrola|Funkcija|
|---|---|
|Lijeva strelica|Povratak na prethodni potez|
|Desna strelica|Prelazak na sljedeći potez|
|Home|Prikaz početnog stanja|
|End|Povratak na trenutno stanje igre|
|R|Ponovno pokretanje iste table|
|M|Povratak u glavni meni|

Moguće je pregledati prethodne poteze, uključujući trouglove koje su igrači nacrtali i obrazloženja poteza koje je AI prikazivao.

## 4. Terminalski interfejs

Pokretanjem `triba.py` otvara se jednostavan interfejs u terminalu.

Korisnik prvo unosi broj redova i kolona, a zatim bira jedan od četiri načina rada:

1. Čovjek vs čovjek.
    
2. Čovjek vs računar.
    
3. Računar vs računar.
    
4. Simulacija računara protiv nasumičnog protivnika.
    

Kod ljudskih poteza unose se indeksi tri odabrane tačke, razdvojeni razmacima. Unos `q` prekida partiju.

Četvrti način rada automatski pokreće 1000 partija, pri čemu AI u polovini partija igra prvi, a u drugoj polovini drugi. Rezultati se čuvaju u tekstualnoj datoteci `simulacije_mxn.txt`, zajedno s redoslijedom poteza i brojevima izgubljenih partija.

## 5. AI protivnik

AI koristi iscrpnu pretragu mogućih nastavaka igre kako bi pokušao pronaći potez koji protivnika dovodi u gubitničku poziciju.

Osnovni algoritam:

- generiše legalne poteze;
    
- određuje koji se potezi međusobno isključuju;
    
- pretražuje moguće nastavke igre rekurzivnim postupkom;
    
- pamti već analizirane pozicije kako bi izbjegao ponavljanje istih proračuna.
    

Za efikasniju pretragu koristi se predstavljanje skupova poteza pomoću bitmaski, kao i sortiranje poteza prema broju drugih poteza koje isključuju.

Pretraga je ograničena vremenskim i računarskim resursima. Kada ne uspije pronaći pobjednički potez u raspoloživom vremenu, AI koristi rezervni heuristički izbor poteza, nazvan **Swindle**. Zbog toga AI nije garantovano nepobjediv protiv optimalnog protivnika.

## 6. Struktura projekta

- `triba.py` – implementacija igre, provjera legalnosti poteza, generisanje različitih rasporeda tačaka, AI algoritam i terminalski interfejs.
    
- `gui.py` – grafički interfejs, upravljanje partijama, prikaz table i pregled prethodnih poteza.
    

Projekat koristi Pythonove standardne biblioteke, dok je za grafički interfejs potrebna dodatna biblioteka Pygame.