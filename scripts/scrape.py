import os
import json
import re
import requests
from bs4 import BeautifulSoup

API_URL = "https://fandom.com"
PARAMS = {
    "action": "parse",
    "page": "Rebirths",
    "format": "json",
    "prop": "text|revid"
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://fandom.com"
}

SUPERSCRIPT_MAP = {
    "¹": "Gold",
    "²": "Diamond",
    "³": "Rainbow",
    "⁴": "Beskar",
    "⁵": "Galactic",
    "⁶": "Stellar",
    "⁷": "Kyber (Activo)",
    "⁻": "No requerido después (o variante inferior)"
}

def parse_droid_entry(raw_text):
    text = raw_text.strip()
    if not text or text == "-" or text.lower() == "none":
        return None

    future_rarity = None
    for sym, label in SUPERSCRIPT_MAP.items():
        if sym in text:
            future_rarity = label
            text = text.replace(sym, "").strip()

    rarities = ["Scourge", "Kyber", "Stellar", "Galactic", "Beskar", "Rainbow", "Diamond", "Gold", "Silver", "Bronze"]
    req_rarity = "Base"
    for r in rarities:
        pattern = re.compile(rf"\b{r}\b", re.IGNORECASE)
        if pattern.search(text):
            req_rarity = r
            text = pattern.sub("", text).strip()
            break

    droid_name = re.sub(r"\s+", " ", text).strip(" -–(),")
    if not droid_name:
        return None

    return {
        "droid": droid_name,
        "requiredRarity": req_rarity,
        "futureMaxRarity": future_rarity,
        "keep": future_rarity is not None and "No requerido" not in future_rarity
    }

def main():
    print("Descargando datos desde Fandom API...")
    session = requests.Session()
    response = session.get(API_URL, params=PARAMS, headers=HEADERS, timeout=25)
    response.raise_for_status()
    data = response.json()

    html_content = data["parse"]["text"]["*"]
    rev_id = data["parse"]["revid"]
    soup = BeautifulSoup(html_content, "html.parser")

    tables = soup.find_all("table", class_="wikitable")
    paths_data = {}

    for idx, table in enumerate(tables, start=1):
        path_key = f"Path {idx}"
        rows = table.find_all("tr")
        rebirth_list = []

        for row in rows[1:]:
            cols = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
            if len(cols) < 3:
                continue

            level = cols[0]
            credits = cols[1]
            droids_raw = cols[2:]

            requirements = []
            for cell in droids_raw:
                for part in re.split(r"[,;/\n]+", cell):
                    parsed = parse_droid_entry(part)
                    if parsed:
                        requirements.append(parsed)

            if requirements:
                rebirth_list.append({
                    "level": level,
                    "credits": credits,
                    "requirements": requirements
                })

        if rebirth_list:
            paths_data[path_key] = rebirth_list

    os.makedirs("data", exist_ok=True)
    output = {
        "revision_id": rev_id,
        "source": "https://fandom.com",
        "paths": paths_data
    }

    with open("data/rebirths.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Éxito: {len(paths_data)} rutas guardadas (Revisión #{rev_id}).")

if __name__ == "__main__":
    main()
