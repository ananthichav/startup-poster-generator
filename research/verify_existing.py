import json
from extractor import create_company_json, save_company_json
from verifier import verify_company_data

with open("data/raw_results.json", "r", encoding="utf-8") as file:
    results = json.load(file)

startup_name = "Databricks"

company_json = create_company_json(
    startup_name,
    results
)

save_company_json(company_json)

verified_facts = verify_company_data(
    company_json,
    results
)

with open("data/verified_facts.json", "w", encoding="utf-8") as file:
    json.dump(
        verified_facts,
        file,
        indent=4,
        ensure_ascii=False
    )

print("Updated:")
print("✓ data/generated_company.json")
print("✓ data/verified_facts.json")