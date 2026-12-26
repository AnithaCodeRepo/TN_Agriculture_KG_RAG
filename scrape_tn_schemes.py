
import csv
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.tn.gov.in/"
LISTING_URL = "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="

EXPECTED_DEPARTMENT = "Agriculture - Farmers Welfare Department"

OUTPUT_DIR = Path("scraped_data")
OUTPUT_DIR.mkdir(exist_ok=True)

session = requests.Session()

session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": LISTING_URL
})


def clean_text(value):
    """Clean extracted text without inventing missing information."""
    if not value:
        return ""

    value = re.sub(r"\s+", " ", value)
    return value.strip()


def get_scheme_links():
    """Extract scheme detail links from the official listing page."""

    response = session.get(LISTING_URL, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    schemes = []
    seen_urls = set()

    for link in soup.find_all("a", href=True):

        href = link["href"]

        if "scheme_details.php" not in href:
            continue

        detail_url = urljoin(BASE_URL, href)

        if detail_url in seen_urls:
            continue

        seen_urls.add(detail_url)

        scheme_name = clean_text(
            link.get_text(" ", strip=True)
        )

        if scheme_name:
            schemes.append({
                "scheme_name": scheme_name,
                "source_url": detail_url
            })

    return schemes


def extract_scheme_details(html):
    """Extract labelled fields from the scheme details table."""

    soup = BeautifulSoup(html, "lxml")

    scheme_table = None

    for table in soup.find_all("table"):

        table_text = table.get_text(" ", strip=True)

        if "Scheme Title/Name:" in table_text:
            scheme_table = table
            break

    if not scheme_table:
        return None

    details = {}

    for row in scheme_table.find_all("tr"):

        cells = row.find_all(["td", "th"], recursive=False)

        if len(cells) < 2:
            continue

        label = clean_text(
            cells[0].get_text(" ", strip=True)
        )

        value = clean_text(
            cells[1].get_text(" ", strip=True)
        )

        label = label.rstrip(":").strip()

        if label:
            details[label] = value

    return details


def scrape_scheme(scheme, index):

    result = {
        "scheme_id": f"TNA_{index:04d}",
        "scheme_name": scheme["scheme_name"],
        "concerned_department": "",
        "department_validation": "PENDING",
        "sponsored_by": "",
        "funding_pattern": "",
        "beneficiaries": "",
        "benefit_type": "",
        "description": "",
        "eligibility_income": "",
        "eligibility_age_from": "",
        "eligibility_age_to": "",
        "eligibility_community": "",
        "how_to_avail": "",
        "concerned_district": "",
        "organisation_name": "",
        "associated_scheme": "",
        "introduced_on": "",
        "validity": "",
        "scheme_type": "",
        "uploaded_file": "",
        "detail_text": "",
        "source_url": scheme["source_url"],
        "source_listing_url": LISTING_URL,
        "detail_status": "REVIEW_REQUIRED"
    }

    try:

        response = session.get(
            scheme["source_url"],
            timeout=30
        )

        response.raise_for_status()

        details = extract_scheme_details(response.text)

        if not details:
            result["detail_status"] = "TABLE_NOT_FOUND"
            return result

        # Map official website labels to structured fields.
        field_mapping = {
            "concerned_department": "Concerned Department",
            "sponsored_by": "Sponsered By",
            "funding_pattern": "Funding Pattern",
            "beneficiaries": "Beneficiaries",
            "benefit_type": "Types of Benefits",
            "description": "Description",
            "eligibility_income": "Income",
            "eligibility_age_from": "Age From",
            "eligibility_age_to": "Age To",
            "eligibility_community": "Community",
            "how_to_avail": "How To avail",
            "concerned_district": "Concerned District",
            "organisation_name": "Organisation Name",
            "associated_scheme": "Associated Scheme",
            "introduced_on": "Introduced On",
            "scheme_type": "Scheme Type",
            "uploaded_file": "Uploaded File"
        }

        for output_field, website_label in field_mapping.items():

            result[output_field] = details.get(
                website_label, ""
            )

        result["validity"] = details.get(
            "Validity of the Scheme", ""
        )

        # Use the official department field for validation.
        department = result["concerned_department"].lower()

        if "agriculture" in department:
            result["department_validation"] = "AGRICULTURE"
        elif department:
            result["department_validation"] = "OTHER_DEPARTMENT"
        else:
            result["department_validation"] = "UNKNOWN"

        # Preserve all extracted fields as readable text.
        result["detail_text"] = "\n".join(
            f"{key}: {value}"
            for key, value in details.items()
            if value
        )

        official_title = details.get("Scheme Title/Name", "")

        if official_title:
            result["scheme_name"] = official_title

        if result["concerned_department"] and official_title:
            result["detail_status"] = "SUCCESS"
        else:
            result["detail_status"] = "REVIEW_REQUIRED"

    except requests.RequestException as error:

        result["detail_status"] = "REQUEST_ERROR"
        result["detail_text"] = str(error)

    except Exception as error:

        result["detail_status"] = "EXTRACTION_ERROR"
        result["detail_text"] = str(error)

    return result


def main():

    print("Connecting to Tamil Nadu Government portal...\n")

    schemes = get_scheme_links()

    print("Total scheme links discovered:", len(schemes))

    results = []

    for index, scheme in enumerate(schemes, start=1):

        print(
            f"[{index}/{len(schemes)}] "
            f"Scraping: {scheme['scheme_name']}"
        )

        result = scrape_scheme(scheme, index)
        results.append(result)

        time.sleep(0.5)

    # Save JSON.
    json_path = OUTPUT_DIR / "tn_agriculture_schemes.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Save CSV.
    csv_path = OUTPUT_DIR / "tn_agriculture_schemes.csv"

    if results:

        with open(
            csv_path,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys()
            )

            writer.writeheader()
            writer.writerows(results)

    successful = sum(
        item["detail_status"] == "SUCCESS"
        for item in results
    )

    agriculture = sum(
        item["department_validation"] == "AGRICULTURE"
        for item in results
    )

    other_departments = sum(
        item["department_validation"] == "OTHER_DEPARTMENT"
        for item in results
    )

    print("\n========== SCRAPING SUMMARY ==========")
    print("Total schemes:", len(results))
    print("Successfully extracted:", successful)
    print("Agriculture department:", agriculture)
    print("Other departments:", other_departments)

    print(
        "Pages requiring review:",
        len(results) - successful
    )

    print("JSON saved:", json_path)
    print("CSV saved:", csv_path)


if __name__ == "__main__":
    main()
