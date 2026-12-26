
import json
import requests
from bs4 import BeautifulSoup

with open(
    "scraped_data/tn_agriculture_schemes.json",
    "r",
    encoding="utf-8"
) as f:
    schemes = json.load(f)

scheme = schemes[0]
scheme_name = scheme["scheme_name"]

headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="
}

response = requests.get(
    scheme["source_url"],
    headers=headers,
    timeout=30
)

html = response.text

print("\n========== RAW HTML INSPECTION ==========")

# 1. Print the beginning of the HTML
print("\n1. FIRST 2000 CHARACTERS:")
print(html[:2000])

# 2. Locate the scheme name
position = html.find(scheme_name)

print("\n2. SCHEME NAME POSITION:", position)

if position != -1:
    print("\n3. HTML AROUND SCHEME NAME:")
    print(html[max(0, position - 1500):position + 4000])

# 3. Try different HTML parsers
for parser in ["html.parser", "lxml"]:
    soup = BeautifulSoup(html, parser)

    print(f"\n4. PARSER: {parser}")
    print("Body exists:", soup.body is not None)
    print("Body text length:", len(soup.get_text(strip=True)))

    print("\nExtracted text preview:")
    print(soup.get_text(separator="\n", strip=True)[:3000])

# 4. Save original HTML for inspection
with open(
    "scraped_data/debug_detail_page.html",
    "w",
    encoding="utf-8"
) as f:
    f.write(html)

print("\nRaw HTML saved to scraped_data/debug_detail_page.html")
print("\n========== INSPECTION COMPLETE ==========")
