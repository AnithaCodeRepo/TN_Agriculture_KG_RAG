import json
import requests

# Load the scraped JSON
with open(
    "scraped_data/tn_agriculture_schemes.json",
    "r",
    encoding="utf-8"
) as file:
    schemes = json.load(file)

# Select the first scheme
scheme = schemes[0]

print("Scheme name:", scheme["scheme_name"])
print("Detail URL:", scheme["source_url"])

# Request the detail page
session = requests.Session()

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="
}

response = session.get(
    scheme["source_url"],
    headers=headers,
    timeout=30
)

print("\n========== DIAGNOSTIC RESULTS ==========")
print("HTTP Status:", response.status_code)
print("Requested URL:", response.request.url)
print("Final URL:", response.url)
print("Redirect history:", [
    r.status_code for r in response.history
])
print("Content length:", len(response.text))
print("Page title:", response.text[:500])
print("========================================")