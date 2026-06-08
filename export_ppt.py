import json
import os
import re
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN

CYAN = RGBColor(0, 229, 255)
WHITE = RGBColor(255, 255, 255)
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(210, 210, 210)
DARK = RGBColor(31, 41, 55)

SLIDE_W = 8.27
SLIDE_H = 11.69


def clean_path(path):
    return path.replace("../", "") if path else ""


def safe_filename(name):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name)


def add_text(slide, text, x, y, w, h, size=12, bold=False, color=WHITE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = str(text or "")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_title(slide, text, x, y):
    add_text(slide, text, x, y, 3.4, 0.35, 22, True, CYAN)


def add_image_or_initial(slide, path, initials, x, y, w, h):
    path = clean_path(path)

    if path and os.path.exists(path) and not path.lower().endswith(".svg"):
        slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
        return

    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = DARK
    shape.line.fill.background()

    add_text(slide, initials, x, y + h * 0.32, w, h * 0.35, 18, True, CYAN)


def add_line(slide, x, y, w):
    line = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = CYAN
    line.line.fill.background()


def main():
    with open("data/generated_company.json", "r", encoding="utf-8") as f:
        company = json.load(f)

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BLACK

    # Header
    add_image_or_initial(slide, company.get("logo_url", ""), company["company_name"][:2], 0.35, 0.45, 1.25, 0.85)

    add_text(slide, company["company_name"], 1.85, 0.35, 5.9, 0.65, 42, True)
    add_text(slide, company.get("tagline", ""), 1.85, 1.15, 5.9, 0.3, 15)

    meta = []
    if company.get("founded"):
        meta.append(f"Founded: {company['founded']}")
    if company.get("headquarters"):
        meta.append(f"HQ: {company['headquarters']}")
    if company.get("industry"):
        meta.append(f"Industry: {company['industry']}")
    if company.get("employees"):
        meta.append(f"Employees: {company['employees']}")

    add_text(slide, "    ".join(meta), 1.85, 1.55, 5.9, 0.32, 9, True)

    if company.get("website"):
        add_text(slide, f"Website: {company['website']}", 1.85, 1.9, 5.9, 0.25, 9)

    add_line(slide, 0.35, 2.45, 7.55)

    # Columns
    left_x = 0.35
    right_x = 4.5

    y = 2.85
    add_title(slide, "Company Description", left_x, y)
    y += 0.45
    add_text(slide, company.get("description", ""), left_x, y, 3.55, 1.05, 12)
    y += 1.15

    if company.get("differentiator"):
        add_text(slide, "Core Differentiator", left_x, y, 3.4, 0.25, 15, True)
        y += 0.3
        add_text(slide, company["differentiator"], left_x, y, 3.55, 0.75, 11)
        y += 0.9

    if company.get("products_services"):
        add_title(slide, "Products & Services", left_x, y)
        y += 0.45
        for item in company["products_services"][:6]:
            add_text(slide, f"│ {item}", left_x, y, 3.4, 0.24, 11)
            y += 0.28
        y += 0.2

    if company.get("key_insights"):
        add_title(slide, "Relevant Insights", left_x, y)
        y += 0.45
        for item in company["key_insights"][:3]:
            add_text(slide, f"│ {item}", left_x, y, 3.55, 0.45, 10)
            y += 0.5

    # Right column
    y = 2.85
    add_title(slide, "Key People", right_x, y)
    y += 0.55

    for founder in company.get("founders", [])[:5]:
        add_image_or_initial(slide, founder.get("image_url", ""), founder.get("name", "?")[:1], right_x, y, 0.55, 0.55)
        add_text(slide, founder.get("name", ""), right_x + 0.72, y, 2.6, 0.24, 13, True)
        add_text(slide, founder.get("role", ""), right_x + 0.72, y + 0.25, 2.6, 0.24, 11, False, GREY)
        y += 0.75

    funding = company.get("funding", {})
    y += 0.2
    add_title(slide, "Funding / Growth", right_x, y)
    y += 0.5

    if funding.get("total_funding"):
        amount = funding["total_funding"].replace("€", "EUR ")
        add_text(slide, amount, right_x, y, 3.1, 0.55, 26, True, CYAN)
        y += 0.6

    if funding.get("latest_round"):
        add_text(slide, f"Latest Round: {funding['latest_round']}", right_x, y, 3.0, 0.25, 11)
        y += 0.3

    if funding.get("latest_amount"):
        amount = funding["latest_amount"].replace("€", "EUR ")
        add_text(slide, f"Latest Raise: {amount}", right_x, y, 3.0, 0.25, 11)
        y += 0.45

    if company.get("timeline"):
        add_title(slide, "Timeline", right_x, y)
        y += 0.45

        for item in company["timeline"][:4]:
            add_text(slide, item.get("year", ""), right_x, y, 0.55, 0.24, 11, True, CYAN)
            add_text(slide, item.get("event", ""), right_x + 0.7, y, 2.5, 0.24, 11)
            y += 0.35

    # Footer
    add_line(slide, 0.35, 10.95, 7.55)
    add_text(slide, f"Sources Reviewed: {len(company.get('sources', []))}", 0.35, 11.05, 2.4, 0.2, 8, False, GREY)
    add_text(slide, "Generated Automatically", 6.1, 11.05, 1.7, 0.2, 8, False, GREY)

    os.makedirs("outputs", exist_ok=True)
    output = f"outputs/{safe_filename(company['company_name'])}_Profile.pptx"
    prs.save(output)
    print(f"PPTX exported successfully: {output}")


if __name__ == "__main__":
    main()