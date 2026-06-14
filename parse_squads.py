#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "beautifulsoup4",
#   "lxml",
# ]
# ///

import csv
import re
from pathlib import Path
from bs4 import BeautifulSoup

HTML_FILE = Path(__file__).parent / "wiki_data.html"
OUT_FILE = Path(__file__).parent / "players_2026.csv"

FIELDNAMES = [
    "number", "name", "position", "birthdate", "age",
    "caps", "goals", "club", "country", "group",
]


def parse_age(text: str) -> str:
    m = re.search(r"aged\s+(\d+)", text)
    return m.group(1) if m else ""


def clean_text(tag) -> str:
    return tag.get_text(separator=" ", strip=True)


def main():
    soup = BeautifulSoup(HTML_FILE.read_text(encoding="utf-8"), "lxml")

    # Walk all relevant elements in document order using the h2 div as anchor
    rows = []
    current_group = ""
    current_country = ""

    # Gather all landmark elements in document order
    landmarks = soup.find_all(
        lambda tag: (
            tag.name == "div" and "mw-heading2" in tag.get("class", [])
        ) or (
            tag.name == "div" and "mw-heading3" in tag.get("class", [])
        ) or (
            tag.name == "table" and "wikitable" in " ".join(tag.get("class", []))
        )
    )

    for element in landmarks:
        classes = element.get("class", [])

        # Group heading (h2)
        if element.name == "div" and "mw-heading2" in classes:
            h2 = element.find("h2")
            if h2:
                text = h2.get_text(strip=True)
                if text.startswith("Group "):
                    current_group = text.split()[-1]

        # Country heading (h3)
        elif element.name == "div" and "mw-heading3" in classes:
            h3 = element.find("h3")
            if h3 and current_group:
                current_country = h3.get_text(strip=True)

        # Player table
        elif element.name == "table" and "wikitable" in " ".join(classes):
            if not current_country:
                continue
            for tr in element.find_all("tr", class_="nat-fs-player"):
                cells = tr.find_all(["td", "th"])
                if len(cells) < 7:
                    continue

                number = cells[0].get_text(strip=True)

                # Position: strip hidden sort span, grab link text
                pos_cell = cells[1]
                pos_link = pos_cell.find("a")
                position = pos_link.get_text(strip=True) if pos_link else pos_cell.get_text(strip=True)

                # Player name: from th with data-sort-value
                name_cell = cells[2]
                name_link = name_cell.find("a")
                name = name_link.get_text(strip=True) if name_link else name_cell.get_text(strip=True)

                # Birthdate and age
                dob_cell = cells[3]
                bday_span = dob_cell.find("span", class_="bday")
                birthdate = bday_span.get_text(strip=True) if bday_span else ""
                age = parse_age(dob_cell.get_text())

                caps = cells[4].get_text(strip=True)
                goals = cells[5].get_text(strip=True)

                # Club: grab the link text (second link; first is the flag)
                club_cell = cells[6]
                club_links = club_cell.find_all("a")
                # Flag link has an img inside; club link does not
                club = ""
                for link in club_links:
                    if not link.find("img"):
                        club = link.get_text(strip=True)
                        break
                if not club:
                    club = club_cell.get_text(strip=True)

                rows.append({
                    "number": number,
                    "name": name,
                    "position": position,
                    "birthdate": birthdate,
                    "age": age,
                    "caps": caps,
                    "goals": goals,
                    "club": club,
                    "country": current_country,
                    "group": current_group,
                })

    with OUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} players to {OUT_FILE}")


if __name__ == "__main__":
    main()
