import os
import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

WIKI_URL = "https://fandom.com"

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
    print("Abriendo Wiki con navegador Chromium...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(WIKI_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("table.wikitable", timeout=30000)
        html_content = page.content()
        browser.close()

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

            level = cols
            credits = cols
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
    from datetime import datetime
    rev_id = datetime.utcnow().strftime("%Y%m%d")

    output = {
        "revision_id": rev_id,
        "source": WIKI_URL,
        "paths": paths_data
    }

    with open("data/rebirths.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Éxito: {len(paths_data)} rutas guardadas ({rev_id}).")

if __name__ == "__main__":
    main()
