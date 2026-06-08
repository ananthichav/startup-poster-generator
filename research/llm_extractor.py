import json
import os
import re
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def clean_json_response(text):
    text = text.strip()
    text = text.replace("```json", "")
    text = text.replace("```", "")

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if match:
        return match.group(0)

    return text


def load_raw_results():
    with open("data/raw_results.json", "r", encoding="utf-8") as file:
        return json.load(file)


def save_company_json(company):
    with open("data/generated_company.json", "w", encoding="utf-8") as file:
        json.dump(company, file, indent=4, ensure_ascii=False)


def extract_with_gemini(startup_name, raw_results):
    prompt = f"""
You are extracting structured startup/company intelligence.

Company name:
{startup_name}

Use ONLY the research results below.
Do not invent facts.
If a field is unknown, use an empty string or empty list.

Return ONLY valid JSON with exactly this schema:

{{
  "company_name": "",
  "tagline": "",
  "logo_url": "",
  "website": "",
  "founded": "",
  "headquarters": "",
  "industry": "",
  "employees": "",
  "description": "",
  "differentiator": "",
  "founders": [
    {{
      "name": "",
      "role": "",
      "image_url": "",
      "linkedin": ""
    }}
  ],
  "funding": {{
    "total_funding": "",
    "latest_round": "",
    "latest_amount": ""
  }},
  "products_services": [],
  "timeline": [
    {{
      "year": "",
      "event": ""
    }}
  ],
  "key_insights": [],
  "sources": []
}}

Rules:
- Description must be clean, professional, and maximum 2 sentences.
- Tagline must be maximum 12 words.
- Timeline event text must be short, maximum 5 words.
- Timeline examples:
  - Company Founded
  - Series C Funding
  - Product Launch
  - Major Partnership
  - Valuation Milestone
- Products/services must be short product/platform names only.
- Do not include full sentences in products/services.
- Do not include raw citations, markdown links, navigation text, image captions, navigation menus, or unrelated news.
- Do not include legal dispute text unless it is central to the company profile.
- Founders must be real people only.
- Founder roles should be specific when available, such as "Co-Founder & CEO".
- Funding values must not confuse valuation with total funding.
- If only valuation is available, put it in total_funding as "Valuation: $X".
- Sources must be URLs used from the research results.
- Do not include explanations outside JSON.
- Keep the final JSON concise enough to fit on an A4 poster.

Research results:
{json.dumps(raw_results, indent=2)}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt
    )

    json_text = clean_json_response(response.text)
    return json.loads(json_text)


if __name__ == "__main__":
    startup_name = input("Enter startup name: ")

    raw_results = load_raw_results()

    company = extract_with_gemini(
        startup_name,
        raw_results
    )

    save_company_json(company)

    print("Gemini extraction complete.")
    print("Saved data/generated_company.json")