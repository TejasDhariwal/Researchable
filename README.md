# Researchable

**Researchable** is an AI-assisted research workspace built with Django. It converts a research brief into a structured report, source-grounded findings, executive summary, presentation slides, speaker notes, citations, and a downloadable PowerPoint deck.

The application uses Groq to plan and write the research, Tavily to discover and extract web sources, and python-pptx to create category-specific `.pptx` presentations from ten domain templates.

## Table of contents

1. [What is this?](#1-what-is-this)
2. [How do I run it?](#2-how-do-i-run-it)
3. [How does it work?](#3-how-does-it-work)
4. [What's inside?](#4-whats-inside)
5. [How do I use it?](#5-how-do-i-use-it)
6. [What data goes in and comes out?](#6-what-data-goes-in-and-comes-out)
7. [How do I train or evaluate it?](#7-how-do-i-train-or-evaluate-it)
8. [How do I fix problems?](#8-how-do-i-fix-problems)
9. [Where can I learn more?](#9-where-can-i-learn-more)
10. [What should I do next?](#10-what-should-i-do-next)

---

## 1. What is this?

### Introduction

Researchable is designed for students, researchers, analysts, communicators, and professionals who need to move from an open-ended topic to a review-ready research package.

The interface guides users through a two-part questionnaire covering:

- research topic and objective;
- role for the AI and intended audience;
- analysis depth;
- topic scope and preferred evidence types;
- report length and presentation length;
- desired outputs and optional custom details.

The generated output page provides an executive summary, organized findings, section-level source links, limitations, references, an interactive presentation preview, PDF/print support, copy actions, and a `.pptx` download.

### Technology stack

- **Backend:** Django 6.1
- **AI research generation:** Groq SDK, `openai/gpt-oss-120b`
- **Web search and extraction:** Tavily
- **Optional category routing:** Google Gen AI SDK with Gemini
- **Presentation generation:** python-pptx
- **Database:** SQLite locally; PostgreSQL through `DATABASE_URL` in hosted deployments
- **Static files:** WhiteNoise
- **Frontend:** Django templates, vanilla JavaScript, and CSS

---

## 2. How do I run it?

### Prerequisites

- Python 3.13 is recommended because the included virtual environment uses Python 3.13.
- A Groq API key.
- A Tavily API key.
- An optional Gemini API key for AI-based domain classification.
- Microsoft PowerPoint or a compatible presentation viewer for opening generated decks.

### 1. Clone the repository

```bash
git clone https://github.com/TejasDhariwal/Researchable.git
cd Researchable
```

### 2. Create and activate a virtual environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the repository root:

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key

# Optional: enables Gemini category classification
GEMINI_API_KEY=your_gemini_api_key

# Recommended outside local development
SECRET_KEY_RESEARCHABLE=replace-with-a-long-random-secret
```

`GEMINI_API_KEY` is optional. If it is missing or classification fails, the application falls back to a keyword-based category router.

For a hosted PostgreSQL deployment, set `DATABASE_URL`. Otherwise, Django uses `ResearchFlow/db.sqlite3`.

### 5. Prepare the database

```bash
python ResearchFlow/manage.py migrate
python ResearchFlow/manage.py collectstatic --no-input
```

### 6. Start the development server

```bash
python ResearchFlow/manage.py runserver
```

Open <http://127.0.0.1:8000/>.

### 7. Run tests

```bash
python ResearchFlow/manage.py test coreApp
```

### Render deployment

The included `build.sh` performs:

```bash
pip install -r requirements.txt
python ResearchFlow/manage.py collectstatic --no-input
python ResearchFlow/manage.py migrate
```

Configure the platform with:

- **Python environment:** Python 3.13
- **Build command:** `./build.sh`
- **Start command:** `gunicorn ResearchFlow.wsgi:application --chdir ResearchFlow`
- **Environment:** `SECRET_KEY_RESEARCHABLE`, `GROQ_API_KEY`, `TAVILY_API_KEY`, and optional `GEMINI_API_KEY`
- **Database:** set `DATABASE_URL` to a PostgreSQL connection string

Set `RENDER_EXTERNAL_HOSTNAME` to the deployed hostname. Django automatically enables that hostname in `ALLOWED_HOSTS` and disables debug mode when `RENDER` is present.

---

## 3. How does it work?

### End-to-end workflow

1. **Capture requirements**
   - The questionnaire validates the topic, objective, role, audience, scope, evidence types, outputs, report length, and slide count.
   - Validated requirements are stored in the Django session.

2. **Generate a research plan**
   - `WorkFlow.generate_plan()` sends the requirements to Groq using a strict JSON schema.
   - Groq creates a master prompt, objective, subtopics, focused search queries, evidence requirements, and output structure.

3. **Discover candidate sources**
   - Tavily searches the web for up to five results per query.
   - Candidate URLs are deduplicated in memory.

4. **Extract approved sources**
   - The current flow uses the first three candidate URLs.
   - Tavily extracts up to five distinct URLs in Markdown format; extracted text is limited to 3,000 characters per source for model context.

5. **Generate a source-grounded response**
   - Groq receives the research plan and extracted evidence.
   - The response includes a title, executive summary, report sections, limitations, references, and slide content.
   - Citations are filtered so report and reference URLs must come from the extracted sources.

6. **Build the presentation**
   - The title is classified into one of ten domain categories.
   - python-pptx opens the matching template, clones and populates content layouts, adds speaker notes, moves the closing slide to the end, and saves `ResearchFlow/presentation.pptx`.

7. **Render and export**
   - Django renders the report and presentation preview.
   - Users can download the `.pptx`, copy text, print/save a PDF, browse sources, or submit feedback.

### Architecture

```text
Django request
  -> coreApp questionnaire view
  -> session-backed research requirements
  -> WorkFlow
       -> Groq: plan and structured response
       -> Tavily: search and content extraction
  -> python-pptx presentation builder
       -> Gemini or keyword category classifier
       -> ten domain templates
  -> Django output template
  -> .pptx download
```

---

## 4. What's inside?

```text
Researchable/
|-- build.sh
|-- requirements.txt
|-- README.md
`-- ResearchFlow/
    |-- db.sqlite3
    |-- manage.py
    |-- presentation.pptx
    |-- ResearchFlow/
    |   |-- settings.py
    |   |-- urls.py
    |   |-- asgi.py
    |   `-- wsgi.py
    `-- coreApp/
        |-- models.py
        |-- views.py
        |-- urls.py
        |-- tests.py
        |-- admin.py
        |-- migrations/
        |-- services/
        |   |-- workflow_groq.py
        |   |-- ppt_by_categorized_base_templates.py
        |   `-- Researchable_10_Domain_Templates/
        |       `-- 10 domain-specific .pptx templates
        |-- templates/
        |   |-- home_page.html
        |   |-- questionnaire.html
        |   |-- research_output.html
        |   `-- feedback_widget.html
        `-- style/
            |-- home_page.css
            |-- questionnaire.css
            |-- questionnaire.js
            `-- research_output.css
```

### Main modules

- `coreApp/views.py` — questionnaire validation, research orchestration, downloads, and feedback API.
- `coreApp/models.py` — stores 1–5 star ratings, optional improvement notes, topic, and timestamp.
- `coreApp/services/workflow_groq.py` — Groq JSON generation, Tavily search/extraction, evidence filtering, and slide/report schemas.
- `coreApp/services/ppt_by_categorized_base_templates.py` — domain classification and `.pptx` rendering.
- `coreApp/templates/` — Django UI templates.
- `coreApp/style/` — shared and page-specific CSS/JavaScript.
- `coreApp/tests.py` — questionnaire and validation tests.

### Presentation categories

The deck builder includes templates for:

Technology & Engineering · Business, Finance & Economics · Science & Mathematics · Health, Medicine & Wellness · Education & Training · Governance, Law & Geopolitics · History, Philosophy & Humanities · Environment & Sustainability · Arts, Design & Media · Lifestyle, Society & Sports

---

## 5. How do I use it?

1. Open the home page and select **Get started**.
2. Enter a topic or research question.
3. Choose the analysis depth:
   - descriptive overview;
   - balanced analysis;
   - deep critical evaluation.
4. Select source types, audience, AI role, and any scope or audience details that require custom text.
5. Choose report length and slide count.
6. Select one or more outputs.
7. Submit the questionnaire.
8. Open **Start research** when the confirmation page appears.
9. Review the generated report and presentation.
10. Download the PowerPoint, print/save it as PDF, copy sections, or submit feedback.

Light and dark themes are available, and the preference is stored in browser `localStorage`.

---

## 6. What data goes in and comes out?

### Questionnaire input

| Field | Values or limits |
|---|---|
| `topic` | Required; up to 300 characters |
| `objective` | Required by server validation |
| `role` | Six built-in roles or a custom role up to 200 characters |
| `scope` | Background, developments, use cases, benefits, challenges, case studies, future trends, or other |
| `evidence` | Academic, official, industry, news, case-study, or custom source types |
| `audience` | School, undergraduate, postgraduate, expert, general, business, or custom audience |
| `critical_analysis` | Descriptive, balanced, or deep critical |
| `outputs` | Report, slides, executive summary, and/or reference list |
| `report_word_count` | 500, 1,000, 1,500, or 2,500 preset words; custom 1–50,000 |
| `slide_count` | 5, 8, 12, or 15 preset slides; custom 1–100 |

### Structured research output

The Groq response is constrained to:

```json
{
  "title": "string",
  "executive_summary": "string",
  "report_sections": [
    {
      "heading": "string",
      "content": ["string"],
      "source_urls": ["https://..."]
    }
  ],
  "limitations": ["string"],
  "references": [
    {
      "title": "string",
      "url": "https://..."
    }
  ],
  "slides": [
    {
      "title": "string",
      "key_points": ["string"],
      "speaker_notes": "string"
    }
  ]
}
```

The application restricts report citations and references to URLs extracted during that run.

### Generated files

- `ResearchFlow/presentation.pptx` — overwritten for each research generation.
- Optional browser-generated PDF — produced with the browser print dialog.
- Django session data — stores requirements and the current research topic.
- `UserFeedback` database records — store a rating, notes, topic, and creation time.

**Current limits:** Groq and Tavily API usage is paid or quota-based depending on the providers. The slide-generation pipeline limits the generated slide array to at most 20 entries even if a custom slide count above 20 is submitted.

---

## 7. How do I train or evaluate it?

This project does not train a local machine-learning model. It coordinates hosted AI APIs and a template-based rendering pipeline.

### Core functionality

- **Plan quality:** verify that generated subtopics, search queries, and evidence requirements match the questionnaire.
- **Grounding quality:** compare report claims and citations against the extracted source content.
- **Citation filtering:** ensure all section URLs and references belong to the approved source set.
- **Presentation quality:** inspect deck layout, overflow, speaker notes, and category routing.
- **Fallback behavior:** test with `GEMINI_API_KEY` absent to verify keyword classification.
- **Validation:** run questionnaire tests and add cases for malformed or custom inputs.
- **Feedback:** review `UserFeedback` records in Django admin at `/admin/`.

### Suggested evaluation criteria

- topic and objective accuracy;
- source relevance and URL validity;
- unsupported claim detection;
- coverage of requested scope and audience;
- report and slide consistency;
- limitations and conflicting evidence;
- slide readability and content density;
- generated deck download and template compatibility.

Run the test suite during changes:

```bash
python ResearchFlow/manage.py test coreApp
```

---

## 8. How do I fix problems?

### `GROQ_API_KEY` or `TAVILY_API_KEY` is missing

Confirm that keys exist in `.env` or the process environment. Restart Django after changing environment variables.

### Gemini routing falls back unexpectedly

Confirm `GEMINI_API_KEY` is set. Gemini routing is optional and failures automatically use keyword classification.

### No extracted sources are available

Tavily may find candidates but fail to extract usable content. Check API quota, network access, URL validity, and the `failed_results` response.

### `Template not found`

Confirm all ten files exist under:

```text
ResearchFlow/coreApp/services/Researchable_10_Domain_Templates/
```

### Disallowed host or bad hostname

For local use, keep `localhost` or `127.0.0.1` in the request URL. For hosted use, set `RENDER_EXTERNAL_HOSTNAME` to the public hostname.

### Database migration errors

Retry local migrations:

```bash
python ResearchFlow/manage.py migrate
```

If switching from SQLite to PostgreSQL, set `DATABASE_URL` before running migrations.

### Static files are missing

Run:

```bash
python ResearchFlow/manage.py collectstatic --no-input
```

### Presentation does not download

Generate a research output at least once, then verify that `ResearchFlow/presentation.pptx` exists. The download view returns `404` if the file is missing.

### Form values are rejected

Topic and objective are required. Scope, evidence, and output lists must contain at least one valid choice. Custom `other` fields must be populated and may have character or numeric limits.

---

## 9. Where can I learn more?

- [Django documentation](https://docs.djangoproject.com/)
- [Groq documentation](https://console.groq.com/docs)
- [Tavily documentation](https://docs.tavily.com/)
- [Google Gen AI SDK for Python](https://googleapis.github.io/python-genai/)
- [python-pptx documentation](https://python-pptx.readthedocs.io/)
- [Render Django deployment guide](https://docs.render.com/deploy-django)
- [WhiteNoise documentation](https://whitenoise.readthedocs.io/)

---

## 10. What should I do next?

### Quick start

```bash
git clone https://github.com/TejasDhariwal/Researchable.git
cd Researchable
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python ResearchFlow/manage.py migrate
python ResearchFlow/manage.py runserver
```

Then open <http://127.0.0.1:8000/> and add `.env` API keys before starting a full research run.

### Contributing

1. Create a focused feature or fix branch.
2. Keep Django views thin; place AI and presentation logic in `coreApp/services/`.
3. Add tests for validation and workflow behavior.
4. Run `python ResearchFlow/manage.py test coreApp`.
5. Avoid committing `.env`, database files, generated presentations, API keys, or virtual environments.
6. Open a pull request with setup steps and validation evidence.
