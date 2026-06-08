from tavily import TavilyClient
from dotenv import load_dotenv
from extractor import create_company_json, save_company_json
from verifier import verify_company_data

import os
import json
import sys

load_dotenv()

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

BAD_DOMAINS = [
    "instagram.com",
    "tiktok.com",
    "facebook.com",
    "youtube.com",
    "reddit.com"
]


def is_good_source(url):
    return not any(domain in url.lower() for domain in BAD_DOMAINS)


def search_tavily(query, max_results=5):
    try:
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="advanced"
        )

        return response.get("results", [])

    except Exception as error:
        print(f"Search failed for query: {query}")
        print(error)
        return []


def research_startup(startup_name):
    queries = [
        f"{startup_name} official website",
        f"{startup_name} company about founders products",
        f"{startup_name} founders CEO leadership team",
        f"{startup_name} funding valuation investors",
        f"{startup_name} Crunchbase company profile",
        f"{startup_name} LinkedIn company page",
        f"{startup_name} Wellfound startup profile",
        f"{startup_name} Y Combinator profile",
        f"{startup_name} product services platform",
        f"{startup_name} latest news funding partnership"
    ]

    all_results = []
    seen_urls = set()

    for query in queries:
        print(f"Searching: {query}")

        results = search_tavily(query, max_results=5)

        for result in results:
            url = result.get("url", "")

            if not url:
                continue

            if not is_good_source(url):
                continue

            if url in seen_urls:
                continue

            seen_urls.add(url)

            all_results.append({
                "query": query,
                "title": result.get("title", ""),
                "url": url,
                "content": result.get("content", "")
            })

    return all_results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        startup_name = " ".join(sys.argv[1:])
    else:
        startup_name = input("Enter startup name: ")

    results = research_startup(startup_name)

    with open("data/raw_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    company_json = create_company_json(startup_name, results)
    save_company_json(company_json)

    verified_facts = verify_company_data(company_json, results)

    with open("data/verified_facts.json", "w", encoding="utf-8") as file:
        json.dump(verified_facts, file, indent=4, ensure_ascii=False)

    print("\n")
    print("=" * 80)
    print(f"Research complete for {startup_name}")
    print(f"Found {len(results)} useful results")
    print("Saved:")
    print("✓ data/raw_results.json")
    print("✓ data/generated_company.json")
    print("✓ data/verified_facts.json")