import json
from extractor import create_company_json, save_company_json

with open("data/raw_results.json", "r", encoding="utf-8") as file:
    results = json.load(file)

startup_name = "Databricks"

company_json = create_company_json(startup_name, results)

save_company_json(company_json)

print("Processed existing raw_results.json")
print("Saved updated data/generated_company.json")