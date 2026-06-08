import subprocess
import json
import sys


def run_step(name, command, input_text=None):
    print("\n" + "=" * 80)
    print(f"Running: {name}")
    print("=" * 80)

    subprocess.run(
        command,
        input=input_text,
        text=True,
        check=True
    )


def inject_website_if_provided(website):
    if not website:
        return

    with open("data/generated_company.json", "r", encoding="utf-8") as file:
        company = json.load(file)

    company["website"] = website.strip()

    with open("data/generated_company.json", "w", encoding="utf-8") as file:
        json.dump(company, file, indent=4, ensure_ascii=False)

    print(f"Official website locked: {website}")


def main():
    startup_name = input("Enter startup name: ").strip()
    website = input("Enter official website optional: ").strip()

    if not startup_name:
        print("Startup name cannot be empty.")
        sys.exit(1)

    run_step(
        "Research with Tavily",
        ["python", "research/researcher.py", startup_name]
    )

    run_step(
        "Extract structured data with Gemini",
        ["python", "research/llm_extractor.py"],
        startup_name + "\n"
    )

    inject_website_if_provided(website)

    run_step(
        "Download ranked images",
        ["python", "research/image_downloader.py"]
    )

    run_step(
        "Generate poster HTML",
        ["python", "app.py"]
    )

    run_step(
        "Export editable PowerPoint",
        ["python", "export_ppt.py"]
    )

    run_step(
        "Export final PDF",
        ["python", "export_pdf.py"]
    )

    print("\n" + "=" * 80)
    print("Pipeline complete.")
    print("Generated files:")
    print("- poster_preview.html")
    print("- data/generated_company.json")
    print("- data/verified_facts.json")
    print("- outputs/<Company>_Profile.pptx")
    print("- outputs/<Company>_Profile.pdf")
    print("=" * 80)


if __name__ == "__main__":
    main()