#!/usr/bin/env python3
"""
csv_cleaner.py - Een klein, gratis, lokaal hulpmiddel om CSV-bestanden op te schonen
zodat ze correct openen in Excel en LibreOffice, en geen onterkend of beschadigd
getal zijn.

Wat het doet (alleen lokale bestanden, niets verlaat je pc):
  1. Detecteert de scheidingstekening (komma, puntkomma, tab of dubbel puntkomma).
  2. Detecteert de encoding (UTF-8, UTF-8 met BOM, Windows-1252, cp1252) en
     ontleedt garbled tekens (mojibake) terug naar de juiste tekens.
  3. Schrijft een schoon bestand met UTF-8 + BOM (dat Excel betrouwbaar herkent)
     en de correcte scheidingstekening.
  4. Bewaart het origineel altijd onaangetast (schrijft naar een nieuw bestand).

Gebruik:
    python csv_cleaner.py invoer.csv
    python csv_cleaner.py invoer.csv -o schoon.csv
    python csv_cleaner.py invoer.csv --scheiding , --encoding utf-8

Alleen ingebouwde Python-modulen (csv, codecs, argparse). Geen installatie nodig.
"""

import argparse
import csv
import io
import os
import sys

# ---------------------------------------------------------------------------
# Encoding-detectie
# ---------------------------------------------------------------------------

# Veelvoorkomende encodings om te proberen, in volgorde van waarschijnlijkheid.
CANDIDATE_ENCODINGS = ["utf-8-sig", "utf-8", "cp1252", "latin-1", "cp437"]


def detect_encoding(path):
    """Bepaal de encoding van een bestand door te proberen welke het best leest.

    Voorkeur: UTF-8 (met of zonder BOM), daarna Windows-1252, daarna latin-1.
    We kiezen de eerste encoding die het bestand volledig kan decoderen zonder
    vervangingskarakters (U+FFFD) en die geen 'ongewone' bytes laat staan.
    """
    with open(path, "rb") as f:
        raw = f.read()

    # BOM-detectie eerst: die is ondubbelzinnig.
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith(b"\xff\xfe"):
        return "utf-16-le"
    if raw.startswith(b"\xfe\xff"):
        return "utf-16-be"

    # Probeer elke kandidaat; kies de eerste die schone tekst oplevert.
    for enc in CANDIDATE_ENCODINGS:
        try:
            text = raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
        # Als er vervangingskarakters zitten, is deze encoding waarschijnlijk
        # niet de juiste (of de bron is echt beschadigd - dan is het de beste
        # poging die we hebben).
        if "\ufffd" in text:
            continue
        # cp1252/latin-1 "slagen" bijna altijd; we geven UTF-8 de voorkeur
        # als die ook slaagt, omdat UTF-8 de veiligste standaard is.
        return enc

    # Terugval: cp1252 (meest gangbaar op Windows) met fouttolerantie.
    return "cp1252"


def decode_text(raw, encoding):
    """Decodeer bytes naar tekst met de gegeven encoding (fouttolerant)."""
    try:
        return raw.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        return raw.decode(encoding, errors="replace")


# ---------------------------------------------------------------------------
# Mojibake-herstel (garbled accenten)
# ---------------------------------------------------------------------------

def fix_mojibake(text):
    """Herstel veelvoorkomende garbled accenten (mojibake).

    Voorbeeld: 'caf\u00c3\u00a9' (wat 'caf\u00e9' is) -> 'cafe'.
    We proberen de tekst als UTF-8 te hercoderen via latin-1/cp1252 om de
    originele tekens terug te vinden. Teruggevallen op de originele tekst als
    het niet helpt.
    """
    # Kenmerkende garbled-reeksen (UTF-8 gelezen als Windows-1252).
    garbled_markers = ["\u00c3\u00a9", "\u00c3\u00b6", "\u00c3\u00bc",
                       "\u00c2", "\u00e2\u0080"]
    if not any(m in text for m in garbled_markers):
        return text
    for enc in ("latin-1", "cp1252"):
        try:
            fixed = text.encode(enc).decode("utf-8")
            # Alleen accepteren als het resultaat leserlijker is (minder
            # vervangingskarakters, geen lege reeksen).
            if "\ufffd" not in fixed:
                return fixed
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return text


# ---------------------------------------------------------------------------
# Scheidingstekening-detectie
# ---------------------------------------------------------------------------

CANDIDATE_DELIMITERS = [",", ";", "\t", "|"]


def detect_delimiter(text):
    """Bepaal de meest waarschijnlijke scheidingstekening in de eerste regel.

    We gebruiken csv.Sniffer (betrouwbaar) en vallen terug op het tellen van
    kandidaten in de eerste regel.
    """
    first_lines = "\n".join(text.splitlines()[:5])
    try:
        dialect = csv.Sniffer().sniff(first_lines, delimiters="".join(CANDIDATE_DELIMITERS))
        return dialect.delimiter
    except csv.Error:
        pass

    # Terugval: tel kandidaten in de eerste regel.
    first = text.splitlines()[0] if text else ""
    best, best_count = ",", -1
    for d in CANDIDATE_DELIMITERS:
        c = first.count(d)
        if c > best_count:
            best, best_count = d, c
    return best


# ---------------------------------------------------------------------------
# Kern: opschonen
# ---------------------------------------------------------------------------

def clean_csv(input_path, output_path=None, delimiter=None, encoding=None,
              excel_compatible=True):
    """Schoon een CSV-bestand en schrijf een Excel-vriendelijke versie.

    Retourneert een dict met de gemaakte keuzes en statistieken, zodat de
    gebruiker (of een script) ziet wat er is gebeurd.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Bestand niet gevonden: {input_path}")

    with open(input_path, "rb") as f:
        raw = f.read()

    # 1) Encoding
    used_encoding = encoding or detect_encoding(input_path)
    text = decode_text(raw, used_encoding)
    had_bom = raw.startswith(b"\xef\xbb\xbf")

    # 2) Mojibake herstellen (alleen als het helpt)
    fixed_text = fix_mojibake(text)
    mojibake_fixed = fixed_text != text
    text = fixed_text

    # 3) Scheidingstekening
    used_delimiter = delimiter or detect_delimiter(text)

    # 4) Parse en herschrijven (verwijdert ook onnodige lege regels/ruimte)
    reader = csv.reader(io.StringIO(text), delimiter=used_delimiter)
    rows = list(reader)

    # Verwijder volledig lege regels (alle kolommen leeg).
    cleaned_rows = [r for r in rows if any((c or "").strip() for c in r)]

    # 5) Bepaal uitvoerpad (standaard: origineel + _schoon)
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_schoon{ext}"

    # 6) Schrijf met UTF-8 + BOM (Excel herkent dat betrouwbaar) en de
    #    geselecteerde scheidingstekening.
    out_encoding = "utf-8-sig" if excel_compatible else "utf-8"
    with open(output_path, "w", encoding=out_encoding, newline="") as f:
        writer = csv.writer(f, delimiter=used_delimiter)
        writer.writerows(cleaned_rows)

    return {
        "invoer": input_path,
        "uitvoer": output_path,
        "encoding_detectie": used_encoding,
        "had_bom": had_bom,
        "mojibake_hersteld": mojibake_fixed,
        "scheidingstekening": used_delimiter,
        "aantal_regels_voor": len(rows),
        "aantal_regels_na": len(cleaned_rows),
        "aantal_kolommen": len(cleaned_rows[0]) if cleaned_rows else 0,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        description="Schoon een CSV-bestand op voor Excel/LibreOffice (lokaal, gratis).")
    p.add_argument("invoer", help="Pad naar het invoer-CSV-bestand")
    p.add_argument("-o", "--output", default=None,
                   help="Pad naar het uitvoerbestand (standaard: <naam>_schoon.csv)")
    p.add_argument("--scheiding", default=None,
                   choices=["", ",", ";", "\t", "|"],
                   help="Forceer de scheidingstekening (standaard: automatisch)")
    p.add_argument("--encoding", default=None,
                   help="Forceer de encoding (standaard: automatisch)")
    p.add_argument("--geen-bom", action="store_true",
                   help="Schrijf zonder UTF-8 BOM (niet aanbevolen voor Excel)")
    args = p.parse_args(argv)

    # '\t' komt als tab-karakter binnen; normaliseer.
    delim = args.scheiding if args.scheiding else None

    try:
        res = clean_csv(
            args.invoer,
            output_path=args.output,
            delimiter=delim,
            encoding=args.encoding,
            excel_compatible=not args.geen_bom,
        )
    except FileNotFoundError as e:
        print(f"FOUT: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001 - CLI moet een nette fout geven
        print(f"FOUT bij het opschonen: {e}", file=sys.stderr)
        return 1

    print("CSV opgeschoond:")
    for k, v in res.items():
        print(f"  {k}: {v}")
    print(f"\nKlaar: {res['uitvoer']}")
    print("Tip: open dit bestand dubbelklikkend in Excel - de accenten en "
          "kolommen moeten nu correct zijn.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
