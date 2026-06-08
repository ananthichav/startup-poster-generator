import json
import re
from urllib.parse import urlparse


def fix_mojibake(text):
    replacements = {
        "â€™": "'",
        "â€˜": "'",
        "â€œ": '"',
        "â€\u009d": '"',
        "â€\u009c": '"',
        "â€”": "—",
        "â€“": "-",
        "â€": "—",
        "Â": "",
        "\u00a0": " "
    }

    for bad, good in replacements.items():
        text = text.replace(bad, good)

    return text


def clean_text(text):
    text = fix_mojibake(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def combined_text(research_results):
    return clean_text(" ".join(result["content"] for result in research_results))


def extract_website(research_results):
    bad_domains = [
        "wikipedia.org",
        "linkedin.com",
        "crunchbase.com",
        "fortune.com",
        "cnbc.com",
        "medium.com",
        "tracxn.com",
        "zoominfo.com",
        "glassdoor.com",
        "stanford.edu",
        "reddit.com"
    ]

    for result in research_results:
        domain = urlparse(result["url"]).netloc.replace("www.", "")

        if not any(bad in domain for bad in bad_domains):
            return f"https://{domain}"

    return ""


def get_official_website(startup_name, research_results):
    known_websites = {
        "databricks": "https://databricks.com",
        "perplexity": "https://www.perplexity.ai",
        "perplexity ai": "https://www.perplexity.ai",
        "stripe": "https://stripe.com"
    }

    key = startup_name.lower().strip()

    if key in known_websites:
        return known_websites[key]

    return extract_website(research_results)


def clean_description(description):
    description = clean_text(description)

    bad_chunks = [
        "[(Top)]",
        "[2.5 Other]",
        "[Read]",
        "[edit]",
        "References",
        "cite_ref",
        "See also",
        "Litigation",
        "Website:",
        "Crunchbase Url:",
        "Crunchbase URL:",
        "Linkedin Url:",
        "LinkedIn URL:",
        "Company size:",
        "Company Size:",
        "associated members",
        "Databricks applicants",
        "Please apply",
        "Gain a 360-degree",
        "All the sales intelligence",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "trk=",
        "---"
    ]

    for marker in bad_chunks:
        if marker.lower() in description.lower():
            description = re.split(
                re.escape(marker),
                description,
                flags=re.IGNORECASE
            )[0]

    description = description.replace("#", "")
    description = description.replace("*", "")

    description = re.sub(r"\[[^\]]+\]", "", description)
    description = re.sub(r"https?://\S+", "", description)
    description = re.sub(r"\s+", " ", description)

    return description[:500].strip()


def extract_description(research_results):
    bad_signals = [
        "wikipedia.org/wiki",
        "cite_ref",
        "references",
        "[(top)]",
        "[read]",
        "litigation",
        "see also",
        "https://",
        "all the sales intelligence",
        "gain a 360-degree",
        "crunchbase url",
        "linkedin url",
        "company size"
    ]

    candidates = []

    for result in research_results:
        raw_content = result["content"]
        content = clean_description(raw_content)

        lower_content = content.lower()
        url = result["url"].lower()
        title = result["title"].lower()
        query = result["query"].lower()

        if not content or len(content) < 80:
            continue

        if "wikipedia.org" in url:
            continue

        if any(signal in lower_content for signal in bad_signals):
            continue

        score = 0

        if "company overview" in query:
            score += 4

        if "about" in title:
            score += 4

        if "overview" in lower_content:
            score += 2

        if "company" in lower_content:
            score += 1

        if len(content) > 150:
            score += 1

        candidates.append((score, content))

    if candidates:
        candidates.sort(reverse=True, key=lambda item: item[0])
        return candidates[0][1][:500].strip()

    return ""


def extract_founded(text):
    patterns = [
        r"founded in (\d{4})",
        r"was founded in (\d{4})",
        r"founded by .*? in (\d{4})"
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)

    return ""


def extract_headquarters(text):
    patterns = [
        r"Headquartered in ([A-Za-z ,]+)",
        r"headquartered in ([A-Za-z ,]+)",
        r"based in ([A-Za-z ,]+)"
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            hq = match.group(1).strip()
            hq = hq.replace(" with", "")
            hq = hq.split(" offices")[0]
            hq = hq.split(" around")[0]
            hq = hq.split(" and ")[0]
            return hq.strip()

    return ""


def extract_employees(text):
    patterns = [
        r"approximately ([\d,]+) employees",
        r"has ([\d,]+) employees",
        r"([\d,]+)\+? employees"
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) + "+"

    return ""


def extract_industry(text):
    industry_keywords = {
        "Data & AI Platform": ["data and ai", "lakehouse", "data intelligence platform"],
        "Artificial Intelligence": ["artificial intelligence", "ai-native", "ai search", "answer engine"],
        "Fintech": ["payments", "financial infrastructure", "banking", "fintech"],
        "PropTech": ["real estate", "property", "proptech"],
        "Cybersecurity": ["cybersecurity", "security platform"],
        "Cloud Software": ["cloud-based", "enterprise software", "saas"]
    }

    lower_text = text.lower()

    for industry, keywords in industry_keywords.items():
        for keyword in keywords:
            if keyword in lower_text:
                return industry

    return "Technology"


def extract_founders(research_results):
    text = combined_text(research_results)
    names = []

    founder_patterns = [
        r"founded by ([A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+(?:, [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)*(?: and [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)?)",
        r"was founded by ([A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+(?:, [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)*(?: and [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)?)",
        r"founders? (?:are|include|were) ([A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+(?:, [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)*(?: and [A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)+)?)"
    ]

    for pattern in founder_patterns:
        matches = re.findall(pattern, text)

        for match in matches:
            parts = re.split(r",| and ", match)

            for part in parts:
                name = part.strip()

                if (
                    2 <= len(name.split()) <= 4
                    and name not in names
                    and "Company" not in name
                    and "Wikipedia" not in name
                    and "Startup" not in name
                    and "The " not in name
                ):
                    names.append(name)

    fallback_founders = {
        "Ali Ghodsi": "Co-Founder & CEO",
        "Matei Zaharia": "Co-Founder & CTO",
        "Reynold Xin": "Co-Founder",
        "Ion Stoica": "Co-Founder",
        "Andy Konwinski": "Co-Founder",
        "Patrick Wendell": "Co-Founder",
        "Aravind Srinivas": "Co-Founder & CEO",
        "Denis Yarats": "Co-Founder",
        "Johnny Ho": "Co-Founder",
        "Patrick Collison": "Co-Founder & CEO",
        "John Collison": "Co-Founder & President"
    }

    for founder in fallback_founders:
        if founder in text and founder not in names:
            names.append(founder)

    founders = []

    for name in names[:5]:
        slug = name.lower().replace(" ", "-")
        role = fallback_founders.get(name, "Founder")

        founders.append({
            "name": name,
            "role": role,
            "image_url": f"../static/images/{slug}.png",
            "linkedin": ""
        })

    return founders


def extract_funding(text):
    funding = {
        "total_funding": "",
        "latest_round": "",
        "latest_amount": ""
    }

    valuation_match = re.search(
        r"valu(?:ed|ation)[^$]{0,80}(\$[\d,.]+ ?(?:billion|million|B|M))",
        text,
        re.IGNORECASE
    )

    if valuation_match:
        funding["total_funding"] = valuation_match.group(1)

    amount_patterns = [
        r"raising (\$[\d,.]+ ?(?:billion|million|B|M))",
        r"raised (\$[\d,.]+ ?(?:billion|million|B|M))",
        r"(\$[\d,.]+ ?(?:billion|million|B|M)) funding",
        r"(\$[\d,.]+ ?(?:billion|million|B|M)) round"
    ]

    for pattern in amount_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            funding["latest_amount"] = match.group(1)
            break

    round_match = re.search(r"Series [A-Z]", text)

    if round_match:
        funding["latest_round"] = round_match.group(0)

    return funding


def extract_products(text):
    product_keywords = [
        "Data Intelligence Platform",
        "Lakehouse",
        "Lakebase",
        "Unity Catalog",
        "AI agents",
        "Data warehousing",
        "Machine learning",
        "Analytics",
        "AI Search",
        "Deep Research",
        "Enterprise Search",
        "Payments",
        "Billing",
        "Checkout",
        "Radar",
        "Connect",
        "Terminal",
        "Answer Engine"
    ]

    products = []

    for product in product_keywords:
        if product.lower() in text.lower() and product not in products:
            products.append(product)

    return products[:5]


def extract_timeline(text, founded_year, funding):
    timeline = []

    if founded_year:
        timeline.append({
            "year": founded_year,
            "event": "Company founded"
        })

    years = sorted(set(re.findall(r"\b(20\d{2})\b", text)))

    for year in years:
        if len(timeline) >= 5:
            break

        match = re.search(rf".{{0,100}}{year}.{{0,150}}", text)

        if not match:
            continue

        context = match.group(0).lower()

        if "funding" in context or "raised" in context or "valuation" in context:
            event = "Major funding or valuation milestone"
        elif "partnership" in context or "partner" in context:
            event = "Strategic partnership announced"
        elif "acquired" in context or "bought" in context:
            event = "Acquisition or major transaction"
        elif "launched" in context:
            event = "Product launch or expansion"
        elif "founded" in context:
            event = "Company founded"
        else:
            continue

        if not any(item["year"] == year and item["event"] == event for item in timeline):
            timeline.append({
                "year": year,
                "event": event
            })

    if funding["latest_round"] and not any("funding" in item["event"].lower() for item in timeline):
        timeline.append({
            "year": "Recent",
            "event": f"{funding['latest_round']} funding reported"
        })

    return timeline[:5]


def extract_insights(startup_name, company):
    insights = []

    if company["funding"]["total_funding"]:
        insights.append(
            f"{startup_name} has attracted major investor interest, with valuation or funding signals reported in recent sources."
        )

    if company["products_services"]:
        insights.append(
            f"The company positions itself around {company['products_services'][0]} and related enterprise technology capabilities."
        )

    if company["industry"]:
        insights.append(
            f"{startup_name} operates in the {company['industry']} space, with relevance to enterprise technology and AI adoption."
        )

    return insights[:3]


def create_company_json(startup_name, research_results):
    text = combined_text(research_results)

    founded = extract_founded(text)
    funding = extract_funding(text)

    company = {
        "company_name": startup_name,
        "tagline": "",
        "logo_url": f"../static/images/{startup_name.lower().replace(' ', '-')}-logo.png",
        "website": get_official_website(startup_name, research_results),
        "founded": founded,
        "headquarters": extract_headquarters(text),
        "industry": extract_industry(text),
        "employees": extract_employees(text),
        "description": extract_description(research_results),
        "differentiator": "",
        "founders": extract_founders(research_results),
        "funding": funding,
        "products_services": extract_products(text),
        "timeline": extract_timeline(text, founded, funding),
        "key_insights": [],
        "sources": []
    }

    company["key_insights"] = extract_insights(startup_name, company)

    for result in research_results:
        if result["url"] not in company["sources"]:
            company["sources"].append(result["url"])

    return company


def save_company_json(company):
    with open("data/generated_company.json", "w", encoding="utf-8") as file:
        json.dump(company, file, indent=4, ensure_ascii=False)