import json

with open("data/generated_company.json", "r", encoding="utf-8") as f:
    company = json.load(f)

with open("outputs/source_report.txt", "w", encoding="utf-8") as f:
    f.write(f"Company: {company['company_name']}\n\n")

    for source in company["sources"]:
        f.write(source + "\n")

print("Saved outputs/source_report.txt")