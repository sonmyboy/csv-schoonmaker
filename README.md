# CSV Schoonmaker

Een klein, gratis, **lokaal** hulpmiddel dat een CSV-bestand opschont zodat het
correct opent in Excel en LibreOffice: juiste kolommen, nette accenten, en getallen
die niet verdwijnen of vervormd worden.

Alles blijft op jouw pc. Geen upload, geen internet, geen account, geen kosten, en
geen installatie: alleen ingebouwde Python-modulen (`csv`, `io`, `argparse`).

## Welk probleem lost het op?

Je krijgt een CSV-bestand uit een boekhoud-, webwinkel- of CRM-systeem en opent het
in Excel. Drie veelvoorkomende klachten:

1. **Alles in één kolom.** Excel splitst op de scheidingstekening van je regionale
   instellingen, niet op wat er in het bestand staat. Een komma-bestand opent dan
   ongesplit (in de meeste Europese landen is de regionale scheiding een puntkomma).
2. **Garbled accenten.** Een UTF-8-bestand dat als Windows-1252 wordt gelezen toont
   `Ã©` waar `é` hoort (mojibake).
3. **Excel verandert je getallen.** Lange ID's worden `1.23E+15`, leading zeros
   verdwijnen (`01234` → `1234`), en "datums" worden herschreven.

Deze tool leest het bestand, detecteert de encoding en de scheidingstekening,
herstelt garbled accenten, en schrijft een Excel-vriendelijke versie. **Het origineel
blijft altijd onaangetast.**

## Wat het doet

| Stap | Gedrag |
|---|---|
| Encoding detecteren | UTF-8, UTF-8 met BOM, Windows-1252, latin-1 (BOM wordt eerst erkend) |
| Scheidingstekening detecteren | komma, puntkomma, tab of `\|` (automatisch, of zelf forceren) |
| Mojibake herstellen | `JosÃ©` → `José`, `MÃ¼ller` → `Müller`, `CafÃ©` → `Café` |
| Lege regels verwijderen | volledig lege regels verdwijnen |
| Uitvoerschrijven | UTF-8 + BOM (Excel herkent dit betrouwbaar) + de correcte scheidingstekening |
| Origineel | blijft onaangetast; uitvoer is standaard `<naam>_schoon.csv` |

## Vereisten

- Python 3.8 of nieuwer (alleen ingebouwde modulen; er staat niets te installeren).

## Gebruik

```bash
# Standaard: detecteert alles en schrijft <naam>_schoon.csv
python csv_cleaner.py invoer.csv

# Eigen uitvoerpad
python csv_cleaner.py invoer.csv -o schoon.csv

# Scheidingstekening of encoding zelf forceren (bijv. als de detectie twijfelt)
python csv_cleaner.py invoer.csv --scheiding ";" --encoding cp1252

# Zonder BOM schrijven (niet aanbevolen voor Excel)
python csv_cleaner.py invoer.csv --geen-bom
```

### Opties

| Optie | Betekenis |
|---|---|
| `-o, --output` | Pad naar het uitvoerbestand (standaard: `<naam>_schoon.csv`) |
| `--scheiding` | Forceer de scheidingstekening: `,` `;` tab `\|` (standaard: automatisch) |
| `--encoding` | Forceer de encoding (standaard: automatisch) |
| `--geen-bom` | Schrijf zonder UTF-8 BOM (niet aanbevolen voor Excel) |

### Voorbeeld (invoer → uitvoer)

Invoer `rommelig.csv` (UTF-8 met BOM, puntkomma, garbled accenten, een lege regel):

```
Klantnummer;Naam;Stad;Bedrag
00123;JosÃ©;Utrecht;12.50
00456;MÃ¼ller;Amsterdam;20
00789;CafÃ© de Baai;Rotterdam;88

01000;An;Den Haag;5
```

Uitvoer `rommelig_schoon.csv` (UTF-8 + BOM, accenten hersteld, lege regel weg,
leading zeros behouden):

```
Klantnummer;Naam;Stad;Bedrag
00123;José;Utrecht;12.50
00456;Müller;Amsterdam;20
00789;Café de Baai;Rotterdam;88
01000;An;Den Haag;5
```

Zie de map `voorbeelden/` voor een echt, door de tool gegenereerd voorbeeld.

## In een script gebruiken

```python
from csv_cleaner import clean_csv

res = clean_csv("invoer.csv", output_path="schoon.csv")
print(res["encoding_detectie"], res["scheidingstekening"], res["mojibake_hersteld"])
```

`clean_csv` retourneert een dict met de gemaakte keuzes en statistieken:
`invoer`, `uitvoer`, `encoding_detectie`, `had_bom`, `mojibake_hersteld`,
`scheidingstekening`, `aantal_regels_voor`, `aantal_regels_na`, `aantal_kolommen`.

## Privacy

De tool werkt uitsluitend met lokale bestanden. Er wordt niets geüpload, er is geen
internetverbinding, geen telemetrie en geen account nodig. Jouw data blijft op jouw
pc.

## Grenzen (eerlijk)

- De tool herkent de vier gangbare encodings en vier scheidingstekens. Heel
  ongewone bestanden (bijv. een eigen encoding of een ongebruikelijk scheidingsteken)
  kun je met `--encoding` en `--scheiding` zelf forceren.
- Het herstelt garbled accenten die uit UTF-8-gelezen-als-Windows-1252 komen;
  ernstig beschadigde bestanden worden zo goed mogelijk gelezen, maar niet altijd
  perfect hersteld.
- Het voorkomt dat Excel getallen vervormt door de waarden als tekst in een
  Excel-vriendelijk bestand te schrijven; het is geen boekhoudtool.

## Licentie

Apache-2.0 — vrij te gebruiken, wijzigen en verdelen. Zie `LICENSE`.
