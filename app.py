import json
from jinja2 import Environment, FileSystemLoader


def fix_mojibake(text):
    if not isinstance(text, str):
        return text

    replacements = {
        "â€™": "'",
        "â€˜": "'",
        "â€œ": '"',
        "â€\u009d": '"',
        "â€\u009c": '"',
        "â€”": "—",
        "â€“": "-",
        "â€": "—",

        # Currency fixes
        "â‚¬": "€",
        "ã‚¬": "€",
        "Â£": "£",
        "Â¥": "¥",

        # Misc encoding garbage
        "ãƒ»": "・",
        "ã": "",

        # Common junk chars
        "Â": "",
        "\u00a0": " "
    }
    text = text.replace("€", "EUR ")
    for bad, good in replacements.items():
        text = text.replace(bad, good)

    return text


def clean_all_strings(obj):
    if isinstance(obj, dict):
        return {
            key: clean_all_strings(value)
            for key, value in obj.items()
        }

    if isinstance(obj, list):
        return [
            clean_all_strings(item)
            for item in obj
        ]

    if isinstance(obj, str):
        return fix_mojibake(obj)

    return obj


def load_startup_data():
    with open(
        "data/generated_company.json",
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    return clean_all_strings(data)


def render_poster(company_data):
    env = Environment(
        loader=FileSystemLoader("templates")
    )

    template = env.get_template("poster.html")

    return template.render(
        company=company_data
    )


def save_poster(html_content):
    with open(
        "poster_preview.html",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(html_content)


if __name__ == "__main__":
    company_data = load_startup_data()

    html_content = render_poster(
        company_data
    )

    save_poster(
        html_content
    )

    print()
    print("=" * 80)
    print("Poster generated successfully!")
    print("Source: data/generated_company.json")
    print("Output: poster_preview.html")
    print("=" * 80)