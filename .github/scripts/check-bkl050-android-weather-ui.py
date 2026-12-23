"""Check Italian UIAutomator snapshots of the isolated Android API 35 weather probe."""
from pathlib import Path
import argparse
import xml.etree.ElementTree as ET

PACKAGE = "it.digitalstargate.bkl050ui"
EMPTY = "Nessun dato per questa notte"
EXPECTED = {
    "cold": ["Registrazione parziale", "Temperatura min–max: 26,3–36,8 °C",
             "Sereno: 78%", "Nuvoloso: 22%", "Coperto: 0%", "Umidità media: 38%", "Vento medio: 3,8 km/h"],
    "missing": ["Storico meteo non disponibile"],
    "cached": ["Temperatura min–max: 21,1–34,8 °C", "Pioggia: Sensore bagnato"],
    "week": ["Da 13/12/26", "A 19/12/26", "4 complete · 2 parziali · 1 senza dati",
             "Sereno 26% · Nuvoloso 6% · Coperto 68%", "Temperatura 0–15,2 °C",
             "Umidità media 87,3%", "Vento medio 6 km/h"],
    "month": ["Da 20/11/26", "A 19/12/26", "25 complete · 3 parziali · 2 senza dati",
              "Sereno 73% · Nuvoloso 3% · Coperto 24%", "Temperatura 0–16 °C",
              "Umidità media 76,7%", "Vento medio 6,9 km/h"],
    "gap": ["15/12/26", EMPTY, "Intervallo min–max per notte · °C"],
    "prev": ["14/12/26", "Registrazione parziale", "Temperatura 0–8,9 °C"],
    "next": ["15/12/26", EMPTY],
    "following": ["16/12/26", "Temperatura 11,9–14,1 °C"],
    "back": ["15/12/26", EMPTY],
    "key16": ["16/12/26", "Notte successiva ›"],
    "key15": ["15/12/26", EMPTY, "‹ Notte precedente"],
}


def verify(folder):
    for name, required in EXPECTED.items():
        root = ET.parse(folder / (name + ".xml")).getroot()
        texts = {node.get("text", "") for node in root.iter("node") if node.get("package") == PACKAGE}
        if name.startswith("key"):
            focused = {child.get("text") for node in root.iter("node")
                       if node.get("package") == PACKAGE and node.get("focused") == "true"
                       for child in node.iter("node") if child.get("package") == PACKAGE}
            if required[-1] not in focused:
                raise ValueError(f"{name}: wrong focus")
        missing = set(required) - texts
        if missing:
            raise ValueError(f"{name}: missing {sorted(missing)}")
        if any("999" in text for text in texts):
            raise ValueError(f"{name}: sentinel displayed")
        if name in ("missing", "gap", "next", "back", "key15") and any(
                text.startswith(("Temperatura min", "Temperatura ", "Vento medio", "Umidità media")) for text in texts):
            raise ValueError(f"{name}: measurements next to missing data")
        print("PASS", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
