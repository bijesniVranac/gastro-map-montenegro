# Prijava mjesta: Google forma · Place sign-up: Google Form

Ova forma puni kartu i aplikaciju novim mjestima. Odgovori se izvoze kao CSV, a `scripts/update_places.py` ih čita **po početku naslova pitanja** (npr. „Naziv"), pa naslove ne treba mijenjati. Tekst poslije „/" može ostati na engleskom.

## Podešavanja forme

1. **Naslov:** „Okusi Crnu Goru: prijavite svoje mjesto / Taste Montenegro: add your business"
2. **Opis:** „Besplatan upis na gastronomsku kartu i u aplikaciju. Podatke provjeravamo prije objave. / Free listing on the food map and app. We check the details before they are published."
3. **Settings → Responses:**
   - *Collect email addresses*: **Do not collect** (e-mail pitamo posebno, kao neobavezno polje).
   - *Limit to 1 response*: **isključeno** (ne traži Google prijavu).
   - *Allow response editing*: isključeno.
4. **Settings → Presentation:** *Show progress bar* uključeno; potvrdna poruka: „Hvala! Javićemo se kad mjesto bude na karti. / Thank you! We will let you know when your place is on the map."
5. **Responses → Link to Sheets:** napravi novu tabelu (tu se čuvaju svi odgovori).
6. **Send → link (🔗) → Shorten URL:** taj link pošalji meni da ga ubacim u aplikaciju.

## Pitanja (tim redom)

| # | Naslov pitanja (tačno ovako) | Tip | Obavezno | Opcije / validacija |
|---|---|---|---|---|
| 1 | `Naziv / Name` | Short answer | da | |
| 2 | `Vrsta mjesta / Type of place` | Multiple choice | da | `Vinarija / Winery` · `Gazdinstvo / Farm` · `Konoba ili restoran / Tavern or restaurant` · `Pijaca / Market` · `Prodavnica / Shop` · `Festival / Festival` |
| 3 | `Šta nudite / What you offer` | Checkboxes | da | `Vino / Wine` · `Rakija / Rakija` · `Sir i kajmak / Cheese and kajmak` · `Pršut i suho meso / Cured meat` · `Med / Honey` · `Maslinovo ulje / Olive oil` · `Riba / Fish` · `Domaća jela / Traditional dishes` · `Kolači / Sweets` · uključi **Other** |
| 4 | `Opis ponude / Your products in a few words` | Paragraph | ne | npr. „kozji sir, pršut, vino vranac" |
| 5 | `Adresa / Address` | Short answer | da | ulica i broj, ili zaselak |
| 6 | `Mjesto / Village or town` | Short answer | da | |
| 7 | `Opština / Municipality` | Dropdown | da | Andrijevica, Bar, Berane, Bijelo Polje, Budva, Cetinje, Danilovgrad, Gusinje, Herceg Novi, Kolašin, Kotor, Mojkovac, Nikšić, Petnjica, Plav, Pljevlja, Plužine, Podgorica, Rožaje, Šavnik, Tivat, Tuzi, Ulcinj, Zeta, Žabljak |
| 8 | `Lokacija na mapi / Map location` | Short answer | ne | Opis pitanja: „Otvorite Google Maps, dugo pritisnite na svoje mjesto i zalijepite koordinate (npr. 42.4247, 18.7712) ili link. / In Google Maps long-press your place and paste the coordinates or the link." |
| 9 | `Radno vrijeme / Opening hours` | Short answer | ne | npr. „pon–sub 9–18, nedjeljom po dogovoru" |
| 10 | `Sezona / Season` | Checkboxes | ne | `Cijele godine / All year`, pa 12 mjeseci: `Januar / January` … `Decembar / December` |
| 11 | `Telefon / Phone` | Short answer | ne | Response validation → Regular expression → Matches → `^\+?[0-9 /()-]{6,20}$`, poruka: „Unesite broj, npr. +382 67 123 456" |
| 12 | `Web ili društvene mreže / Website or social media` | Short answer | ne | |
| 13 | `Degustacija / Tasting` | Multiple choice | da | `Da / Yes` · `Ne / No` |
| 14 | `Potrebna najava / Call ahead needed` | Multiple choice | da | `Da / Yes` · `Ne / No` |
| 15 | `E-mail za kontakt (ne objavljuje se) / Contact e-mail (not published)` | Short answer | ne | Response validation → Text → Email |
| 16 | `Saglasnost / Consent` | Checkboxes | da | jedna opcija: `Saglasan/na sam da se navedeni podaci objave na karti i u aplikaciji / I agree that these details are published on the map and in the app` |

## Kako se odgovori koriste

- **Objavljuje se:** naziv, vrsta, ponuda, adresa i mjesto, lokacija, radno vrijeme, sezona, telefon, web, degustacija, najava.
- **Ne objavljuje se:** e-mail i vrijeme slanja. Izvezeni CSV čuvaj u `data/raw/forms/` (ne ide na GitHub).
- Bez saglasnosti (pitanje 16) skripta unos preskače.
- Svaki novi unos dobija `verification = pending` i u aplikaciji piše „Prijavio vlasnik, čeka našu provjeru". Kad ga provjeriš (telefonom ili posjetom), promijeni status u `data/processed/places_submissions.csv` u `official_source` i ponovo pokreni skriptu.
