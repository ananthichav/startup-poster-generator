from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess
import time
import json
import re


def safe_filename(name):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name)


with open(
    "data/generated_company.json",
    "r",
    encoding="utf-8"
) as file:

    company = json.load(file)

company_name = company["company_name"]

output_name = (
    safe_filename(company_name)
    + "_Profile.pdf"
)

output_path = (
    Path("outputs")
    / output_name
)

output_path.parent.mkdir(
    exist_ok=True
)

server = subprocess.Popen(
    ["python", "-m", "http.server", "8000"]
)

time.sleep(2)

try:

    with sync_playwright() as p:

        browser = p.chromium.launch()

        page = browser.new_page()

        page.goto(
            "http://localhost:8000/poster_preview.html",
            wait_until="networkidle"
        )

        page.pdf(
            path=str(output_path),
            format="A4",
            print_background=True
        )

        browser.close()

finally:

    server.kill()

print(
    f"PDF exported successfully: {output_path}"
)