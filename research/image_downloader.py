from tavily import TavilyClient
from dotenv import load_dotenv
from PIL import Image
from urllib.parse import urlparse, urljoin
from google import genai

import os
import json
import re
import requests
import tempfile
import shutil
import cv2

load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

GEMINI_MODEL = "gemini-3.5-flash"
USE_GEMINI_IMAGE_RANKING = True

BAD_IMAGE_DOMAINS = [
    "pinterest.",
    "facebook.",
    "instagram.",
    "tiktok.",
    "youtube.",
    "gettyimages.",
    "alamy.",
    "shutterstock.",
    "dreamstime.",
    "istockphoto.",
]


def safe_filename(name):
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]+", "-", name)
    return name.strip("-")


def compact(text):
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def clean_founder_name(name):
    name = re.sub(
        r",?\s*(phd|ph\.d\.|mba|md|m\.d\.|msc|ms|bsc)\b\.?",
        "",
        name,
        flags=re.I
    )
    name = re.sub(r"\s+", " ", name)
    return name.strip(" ,")


def clean_domain(url):
    return urlparse(url).netloc.lower().replace("www.", "")


def normalize_website(url):
    if not url:
        return ""

    if not url.startswith("http"):
        url = "https://" + url

    parsed = urlparse(url)

    if not parsed.netloc:
        return ""

    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


def company_domain(company):
    return clean_domain(company.get("website", ""))


def is_bad_image_domain(url):
    return any(domain in url.lower() for domain in BAD_IMAGE_DOMAINS)


def search_image_urls(query, max_results=12):
    try:
        response = tavily.search(
            query=query,
            max_results=max_results,
            include_images=True,
            search_depth="advanced"
        )
        return response.get("images", [])
    except Exception as error:
        print(f"Image search failed: {query}")
        print(error)
        return []


def fetch_official_logo_urls(company):
    website = normalize_website(company.get("website", ""))

    if not website:
        return []

    try:
        response = requests.get(
            website,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )

        if response.status_code != 200:
            return []

        html = response.text
        urls = []

        patterns = [
            r'<link[^>]+rel=["\'][^"\']*logo[^"\']*["\'][^>]+href=["\']([^"\']+)["\']',
            r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\'][^"\']*logo[^"\']*["\']',
            r'<img[^>]+src=["\']([^"\']*(?:logo|brand)[^"\']*)["\']',
        ]

        for pattern in patterns:
            for match in re.findall(pattern, html, flags=re.I):
                urls.append(urljoin(website, match))

        common_paths = [
            "/logo.svg",
            "/logo.png",
            "/assets/logo.svg",
            "/assets/logo.png",
            "/images/logo.svg",
            "/images/logo.png",
            "/static/logo.svg",
            "/static/logo.png",
            "/brand/logo.svg",
            "/brand/logo.png",
        ]

        for path in common_paths:
            urls.append(urljoin(website, path))

        unique = []
        seen = set()

        for url in urls:
            if url not in seen:
                seen.add(url)
                unique.append(url)

        return unique

    except Exception as error:
        print(f"Official logo fetch failed: {error}")
        return []


def download_to_temp(image_url):
    try:
        if is_bad_image_domain(image_url):
            return None

        response = requests.get(
            image_url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15,
            stream=True
        )

        if response.status_code != 200:
            return None

        content_type = response.headers.get("Content-Type", "").lower()
        raw_start = response.content[:300].lower()

        if "svg" in content_type or b"<svg" in raw_start:
            suffix = ".svg"
        elif "png" in content_type:
            suffix = ".png"
        elif "webp" in content_type:
            suffix = ".webp"
        elif "jpeg" in content_type or "jpg" in content_type:
            suffix = ".jpg"
        elif "image" in content_type:
            suffix = ".img"
        else:
            return None

        temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)

        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                temp.write(chunk)

        temp.close()
        return temp.name

    except Exception:
        return None


def is_svg(path):
    if path.lower().endswith(".svg"):
        return True

    try:
        with open(path, "rb") as file:
            return b"<svg" in file.read(300).lower()
    except Exception:
        return False


def validate_raster(path, min_width=80, min_height=80):
    try:
        with Image.open(path) as img:
            width, height = img.size
            return width >= min_width and height >= min_height
    except Exception:
        return False


def image_dimensions(path):
    try:
        with Image.open(path) as img:
            return img.size
    except Exception:
        return (0, 0)


def detect_faces(path):
    try:
        img = cv2.imread(path)

        if img is None:
            return []

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        return face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40)
        )

    except Exception:
        return []


def logo_needs_background(path):
    if not path:
        return False

    if path.lower().endswith(".svg"):
        return True

    try:
        with Image.open(path).convert("RGBA") as img:
            alpha = img.getchannel("A")
            rgb_img = img.convert("RGB")

            visible_pixels = []

            for rgb, a in zip(rgb_img.getdata(), alpha.getdata()):
                if a > 30:
                    visible_pixels.append(rgb)

            if not visible_pixels:
                return False

            avg_brightness = sum(
                (r + g + b) / 3
                for r, g, b in visible_pixels
            ) / len(visible_pixels)

            return avg_brightness < 90

    except Exception:
        return False


def logo_quality_score(path, image_url, company):
    company_key = compact(company["company_name"])
    url_key = compact(image_url)
    official_domain = company_domain(company)
    image_domain = clean_domain(image_url)

    score = 0

    if is_svg(path):
        score += 90
    else:
        if not validate_raster(path, 80, 30):
            return -999

        width, height = image_dimensions(path)
        ratio = width / height if height else 0

        if width >= 150:
            score += 20

        if width >= 400:
            score += 20

        if 0.7 <= ratio <= 8:
            score += 30

        if 1.4 <= ratio <= 7:
            score += 25

        try:
            with Image.open(path).convert("RGBA") as img:
                alpha = img.getchannel("A")
                avg_alpha = sum(alpha.getdata()) / (img.width * img.height)
                if avg_alpha < 245:
                    score += 20
        except Exception:
            pass

    if official_domain and official_domain in image_domain:
        score += 150

    if company_key in url_key:
        score += 80

    if "logo" in url_key:
        score += 60

    if "brand" in url_key:
        score += 30

    return score


def heuristic_founder_score(path):
    if is_svg(path):
        return -999

    if not validate_raster(path, 100, 100):
        return -999

    width, height = image_dimensions(path)
    faces = detect_faces(path)
    ratio = width / height if height else 0

    score = 0

    if len(faces) == 1:
        score += 100
    elif len(faces) > 1:
        score -= 120
    else:
        score -= 50

    if 0.55 <= ratio <= 1.6:
        score += 20

    if width >= 250 and height >= 250:
        score += 20

    return score


def create_preview_png(path):
    if is_svg(path):
        return None

    try:
        with Image.open(path) as img:
            img = img.convert("RGB")
            img.thumbnail((512, 512))

            preview = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            img.save(preview.name, "PNG")
            return preview.name

    except Exception:
        return None


def gemini_validate_logo(company_name, candidate):
    if not USE_GEMINI_IMAGE_RANKING:
        return False

    preview = create_preview_png(candidate["path"])

    if not preview:
        return candidate["is_svg"]

    prompt = f"""
You are validating a startup logo.

Company: {company_name}

Determine whether this image is the standalone official logo, wordmark, icon, or brand mark for this exact company.

Reject:
- partnership graphics
- co-branded images
- images with more than one company's logo
- investor graphics
- announcement images
- event banners
- screenshots
- marketing graphics
- product photos
- people or model photos
- social media posts
- news graphics
- logos for similarly named but different companies
- any image where another brand appears next to {company_name}

Accept only if the image represents ONLY {company_name}'s own logo or brand asset.

Answer with exactly one word:
ACCEPT
or
REJECT
"""

    try:
        response = gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                prompt,
                Image.open(preview)
            ]
        )

        answer = response.text.strip().upper()
        return "ACCEPT" in answer and "REJECT" not in answer

    except Exception as error:
        print(f"Gemini logo validation skipped: {error}")
        return False

    finally:
        try:
            os.remove(preview)
        except Exception:
            pass


def gemini_pick_founder(company_name, target, candidates):
    if not USE_GEMINI_IMAGE_RANKING:
        return None

    usable = []

    for candidate in candidates[:8]:
        preview = create_preview_png(candidate["path"])

        if not preview:
            continue

        usable.append({
            "candidate": candidate,
            "preview": preview
        })

    if not usable:
        return None

    prompt = f"""
You are selecting a founder headshot for a professional company poster.

Company: {company_name}
Person: {target}

Choose ONLY if the image clearly shows this exact person's headshot/profile photo.
Reject group photos, logos, product photos, unrelated people, unclear images, and fashion/model images.
If none are clearly correct, return 0.

Return only one number from 0 to {len(usable)}.
"""

    contents = [prompt]

    for index, item in enumerate(usable, start=1):
        contents.append(f"Image {index}:")
        contents.append(Image.open(item["preview"]))

    try:
        response = gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents
        )

        text = response.text.strip()
        match = re.search(r"\d+", text)

        if not match:
            return None

        choice = int(match.group(0))

        if choice <= 0 or choice > len(usable):
            return None

        return usable[choice - 1]["candidate"]

    except Exception as error:
        print(f"Gemini founder ranking skipped: {error}")
        return None

    finally:
        for item in usable:
            try:
                os.remove(item["preview"])
            except Exception:
                pass


def collect_logo_candidates(image_urls, company):
    candidates = []

    for image_url in image_urls:
        print(f"Trying logo image: {image_url}")

        temp_path = download_to_temp(image_url)

        if not temp_path:
            continue

        score = logo_quality_score(temp_path, image_url, company)

        print(f"Logo quality score: {score}")

        if score > -999:
            candidates.append({
                "url": image_url,
                "path": temp_path,
                "score": score,
                "is_svg": is_svg(temp_path)
            })
        else:
            os.remove(temp_path)

    candidates.sort(key=lambda item: item["score"], reverse=True)
    return candidates


def collect_founder_candidates(image_urls):
    candidates = []

    for image_url in image_urls:
        print(f"Trying founder image: {image_url}")

        temp_path = download_to_temp(image_url)

        if not temp_path:
            continue

        score = heuristic_founder_score(temp_path)

        print(f"Founder heuristic score: {score}")

        if score > -999:
            candidates.append({
                "url": image_url,
                "path": temp_path,
                "score": score,
                "is_svg": is_svg(temp_path)
            })
        else:
            os.remove(temp_path)

    candidates.sort(key=lambda item: item["score"], reverse=True)
    return candidates


def save_svg(temp_path, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(temp_path, output_path)


def save_raster_as_png(temp_path, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with Image.open(temp_path) as img:
        img = img.convert("RGBA")
        img.save(output_path, "PNG")


def save_candidate(candidate, output_base_path):
    if candidate["is_svg"]:
        output_path = output_base_path + ".svg"
        save_svg(candidate["path"], output_path)
    else:
        output_path = output_base_path + ".png"
        save_raster_as_png(candidate["path"], output_path)

    return output_path


def cleanup_candidates(candidates, keep=None):
    for candidate in candidates:
        if keep and candidate["path"] == keep["path"]:
            continue

        try:
            os.remove(candidate["path"])
        except Exception:
            pass


def choose_logo_candidate(company, candidates):
    if not candidates:
        return None

    accepted = []

    for candidate in candidates[:10]:
        if gemini_validate_logo(company["company_name"], candidate):
            accepted.append(candidate)

    if not accepted:
        return None

    accepted.sort(key=lambda item: item["score"], reverse=True)
    return accepted[0]


def choose_founder_candidate(company_name, founder_name, candidates):
    if not candidates:
        return None

    candidates.sort(key=lambda item: item["score"], reverse=True)

    top = candidates[0]

    if top["score"] >= 120:
        return top

    picked = gemini_pick_founder(
        company_name=company_name,
        target=founder_name,
        candidates=candidates
    )

    if picked:
        return picked

    return top if top["score"] >= 90 else None


def update_company_logo(company):
    company["website"] = normalize_website(company.get("website", ""))

    company_name = company["company_name"]
    slug = safe_filename(company_name)

    image_urls = []

    image_urls.extend(fetch_official_logo_urls(company))

    domain = company_domain(company)

    queries = []

    if domain:
        queries.append(f'"{company_name}" logo site:{domain}')

    queries.extend([
        f'"{company_name}" official logo',
        f'"{company_name}" brand logo',
        f'"{company_name}" logo'
    ])

    for query in queries:
        print(f"Searching logo: {query}")
        image_urls.extend(search_image_urls(query))

    seen = set()
    image_urls = [
        url for url in image_urls
        if not (url in seen or seen.add(url))
    ]

    candidates = collect_logo_candidates(image_urls, company)

    picked = choose_logo_candidate(company, candidates)

    if not picked:
        company["logo_url"] = ""
        company["logo_requires_background"] = False
        cleanup_candidates(candidates)
        print("No validated standalone logo found. Using initials fallback.")
        return company

    output_path = save_candidate(
        picked,
        f"static/images/{slug}-logo"
    )

    company["logo_url"] = "../" + output_path
    company["logo_requires_background"] = logo_needs_background(output_path)

    cleanup_candidates(candidates, keep=picked)

    try:
        os.remove(picked["path"])
    except Exception:
        pass

    print(f"Logo saved: {output_path}")
    print(f"Logo requires background: {company['logo_requires_background']}")

    return company


def update_founder_photos(company):
    updated = []

    for founder in company.get("founders", []):
        raw_name = founder.get("name", "").strip()

        if not raw_name:
            continue

        founder_name = clean_founder_name(raw_name)
        slug = safe_filename(founder_name)

        queries = [
            f'"{founder_name}" "{company["company_name"]}" founder headshot',
            f'"{founder_name}" "{company["company_name"]}" founder',
            f'"{founder_name}" linkedin profile photo'
        ]

        image_urls = []

        for query in queries:
            print(f"Searching founder photo: {query}")
            image_urls.extend(search_image_urls(query))

        seen = set()
        image_urls = [
            url for url in image_urls
            if not (url in seen or seen.add(url))
        ]

        candidates = collect_founder_candidates(image_urls)

        picked = choose_founder_candidate(
            company_name=company["company_name"],
            founder_name=founder_name,
            candidates=candidates
        )

        if not picked:
            founder["image_url"] = ""
            cleanup_candidates(candidates)
            print(f"No confident photo found for {raw_name}. Using initials fallback.")
            updated.append(founder)
            continue

        output_path = save_candidate(
            picked,
            f"static/images/{slug}"
        )

        founder["image_url"] = "../" + output_path

        cleanup_candidates(candidates, keep=picked)

        try:
            os.remove(picked["path"])
        except Exception:
            pass

        print(f"Founder photo saved: {output_path}")
        updated.append(founder)

    company["founders"] = updated
    return company


def update_company_images():
    os.makedirs("static/images", exist_ok=True)

    with open("data/generated_company.json", "r", encoding="utf-8") as file:
        company = json.load(file)

    company = update_company_logo(company)
    company = update_founder_photos(company)

    with open("data/generated_company.json", "w", encoding="utf-8") as file:
        json.dump(company, file, indent=4, ensure_ascii=False)

    print("Image update complete.")
    print("Updated data/generated_company.json")


if __name__ == "__main__":
    update_company_images()