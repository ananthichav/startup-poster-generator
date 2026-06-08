# Startup Intelligence Poster Generator

## Overview

Startup Intelligence Poster Generator automatically researches startups, extracts company intelligence, retrieves logos and founder photos, and generates professional startup profile reports.

The system produces:

- One-page startup profile poster
- PDF export
- Editable PowerPoint export

---

## Features

### Research Engine

- Tavily-powered company research
- Multi-source startup discovery
- Official website detection
- Founder and funding research

### AI Extraction

- Gemini-powered information extraction
- Company descriptions
- Founders and leadership
- Products and services
- Funding and growth information
- Timeline generation
- Key insights

### Image Retrieval

- Logo discovery
- Founder photo retrieval
- Image ranking and validation
- Fallback placeholders when confidence is low

### Report Generation

- HTML poster
- PDF export
- Editable PowerPoint export

---

## Architecture

Startup Name

↓

Tavily Research

↓

Gemini Extraction

↓

Website Resolution

↓

Image Retrieval & Ranking

↓

Poster Generation

↓

PowerPoint Export

↓

PDF Export

---

## Installation

```bash
git clone <repo-url>
cd startup-poster-generator

pip install -r requirements.txt
```

Create a `.env` file:

```env
TAVILY_API_KEY=YOUR_KEY
GEMINI_API_KEY=YOUR_KEY
```

---

## Usage

```bash
python run_pipeline.py
```

Example:

```text
Enter startup name: Anthropic
Enter official website optional:
```

Outputs:

```text
outputs/
├── Anthropic_Profile.pdf
├── Anthropic_Profile.pptx
```

---

## Project Structure

```text
startup-poster-generator/
│
├── run_pipeline.py
├── app.py
├── export_pdf.py
├── export_ppt.py
│
├── research/
│   ├── researcher.py
│   ├── llm_extractor.py
│   ├── image_downloader.py
│   └── verifier.py
│
├── templates/
├── static/
├── outputs/
│
├── requirements.txt
└── README.md
```

---

## Known Limitations

- Small startup logos may require manual review.
- Founder photos depend on public web availability.
- Funding data quality depends on public sources.
- Image ranking uses heuristics and Gemini-based selection.

---

## Future Improvements

- LinkedIn integration
- Website scraping pipeline
- Better logo ranking
- Async processing
- Web application interface
- Source verification dashboard

---

## Author

Ananthicha Vimalkumar

MBZUAI