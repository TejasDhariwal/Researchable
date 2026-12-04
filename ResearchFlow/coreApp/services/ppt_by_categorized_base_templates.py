import copy
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple
from pptx import Presentation
from pptx.slide import Slide
from pptx.shapes.base import BaseShape
from pptx.enum.shapes import MSO_SHAPE_TYPE

# Optional Gemini SDK import (falls back to keyword router if unavailable)
try:
    from pydantic import BaseModel
    from google import genai
    from google.genai import types
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent


# =============================================================================
# 1. Category Registry (Maps all 10 Categories to Template Files & Keywords)
# =============================================================================

CategoryKey = Literal[
    "technology_engineering",
    "business_finance_economics",
    "science_mathematics",
    "health_medicine_wellness",
    "education_training",
    "governance_law_geopolitics",
    "history_philosophy_humanities",
    "environment_sustainability",
    "arts_design_media",
    "lifestyle_society_sports",
]

CATEGORY_TEMPLATES: Dict[str, dict] = {
    "technology_engineering": {
        "file": "01_Technology_Engineering.pptx",
        "label": "Technology & Engineering",
        "keywords": [
            "ai", "software", "robotics", "edge", "cloud", "algorithm", "hardware",
            "engineering", "cybersecurity", "machine learning", "automation", "app",
            "database", "architecture", "devops", "iot", "semiconductor", "system",
        ],
    },
    "business_finance_economics": {
        "file": "02_Business_Finance_Economics.pptx",
        "label": "Business, Finance & Economics",
        "keywords": [
            "business", "finance", "economics", "market", "capital", "startup",
            "revenue", "margin", "investment", "strategy", "pricing", "growth",
            "banking", "gdp", "inflation", "valuation", "marketing", "enterprise",
        ],
    },
    "science_mathematics": {
        "file": "03_Science_Mathematics.pptx",
        "label": "Science & Mathematics",
        "keywords": [
            "quantum", "physics", "mathematics", "math", "chemistry", "biology",
            "astronomy", "theorem", "calculus", "statistics", "genome", "particle",
            "experiment", "molecular", "scientific", "equation", "neuroscience",
        ],
    },
    "health_medicine_wellness": {
        "file": "04_Health_Medicine_Wellness.pptx",
        "label": "Health, Medicine & Wellness",
        "keywords": [
            "health", "medicine", "medical", "clinical", "patient", "hospital",
            "diagnostic", "disease", "therapy", "pharma", "mental health", "public health",
            "nutrition", "biomarker", "wellness", "vaccine", "healthcare",
        ],
    },
    "education_training": {
        "file": "05_Education_Training.pptx",
        "label": "Education & Training",
        "keywords": [
            "education", "learning", "curriculum", "classroom", "teaching", "student",
            "pedagogy", "training", "workshop", "onboarding", "university", "school",
            "exam", "literacy", "edtech", "retention", "study",
        ],
    },
    "governance_law_geopolitics": {
        "file": "06_Governance_Law_Geopolitics.pptx",
        "label": "Governance, Law & Geopolitics",
        "keywords": [
            "governance", "law", "legal", "policy", "regulation", "geopolitics",
            "treaty", "constitution", "diplomacy", "government", "sovereignty",
            "court", "compliance", "public sector", "international", "rights",
        ],
    },
    "history_philosophy_humanities": {
        "file": "07_History_Philosophy_Humanities.pptx",
        "label": "History, Philosophy & Humanities",
        "keywords": [
            "history", "philosophy", "ethics", "humanities", "literature", "poetry",
            "stoic", "classical", "civilization", "culture", "ancient", "empire",
            "existentialism", "religion", "historiography", "society", "thought",
        ],
    },
    "environment_sustainability": {
        "file": "08_Environment_Sustainability.pptx",
        "label": "Environment & Sustainability",
        "keywords": [
            "environment", "sustainability", "climate", "renewable", "solar", "carbon",
            "energy", "ecology", "conservation", "biodiversity", "green", "grid",
            "decarbonization", "recycling", "water", "forest", "emissions",
        ],
    },
    "arts_design_media": {
        "file": "09_Arts_Design_Media.pptx",
        "label": "Arts, Design & Media",
        "keywords": [
            "art", "design", "architecture", "media", "film", "cinema", "music",
            "typography", "visual", "gallery", "photography", "storytelling",
            "ux", "ui", "aesthetic", "creative", "minimalism", "journalism",
        ],
    },
    "lifestyle_society_sports": {
        "file": "10_Lifestyle_Society_Sports.pptx",
        "label": "Lifestyle, Society & Sports",
        "keywords": [
            "sports", "athletics", "fitness", "lifestyle", "sleep", "recovery",
            "workout", "travel", "food", "urban life", "community", "habit",
            "performance", "training", "marathon", "football", "cricket",
        ],
    },
}

# Fixed slide indices shared by all 10 templates
TEMPLATE_COVER_IDX = 0
TEMPLATE_NUMBERED_IDX = 1   # 4 numbered rows (01..04)
TEMPLATE_PANEL_IDX = 2      # 5 analysis rows (panel + ◆ OR 5 strip cards)
TEMPLATE_CARDS_IDX = 3      # 2x2 grid of 4 rounded cards
TEMPLATE_CLOSING_IDX = 4    # Thank You slide with Researchable logo

LAYOUT_TO_TEMPLATE_IDX = {
    "numbered": TEMPLATE_NUMBERED_IDX,
    "panel": TEMPLATE_PANEL_IDX,
    "cards": TEMPLATE_CARDS_IDX,
}

LAYOUT_KICKERS = {
    "numbered": "CORE FINDINGS",
    "panel": "STRUCTURED ANALYSIS",
    "cards": "KEY TAKEAWAYS",
}


# =============================================================================
# 2. Category Selection (Gemini API + Keyword Fallback)
# =============================================================================

def _classify_with_gemini(title: str) -> Optional[str]:
    """Use Gemini 2.5 Flash with structured output to pick the best category."""
    if not HAS_GEMINI or not os.getenv("GEMINI_API_KEY"):
        return None

    class CategoryDecision(BaseModel):
        category: CategoryKey

    client = genai.Client()
    categories_desc = "\n".join(
        f"- {key}: {meta['label']}" for key, meta in CATEGORY_TEMPLATES.items()
    )
    prompt = (
        "Classify the following presentation title into the single most appropriate "
        f"category from this list:\n{categories_desc}\n\nTitle: {title}"
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CategoryDecision,
                temperature=0.0,
            ),
        )
        decision = CategoryDecision.model_validate_json(response.text)
        return decision.category
    except Exception as exc:
        print(f"[Router] Gemini classification failed ({exc}); using keyword fallback.")
        return None


def _classify_with_keywords(title: str) -> str:
    """Offline fallback: score each category by keyword overlap with the title."""
    lower_title = title.lower()
    best_cat = "technology_engineering"
    best_score = -1

    for cat_key, meta in CATEGORY_TEMPLATES.items():
        score = sum(
            2 if re.search(rf"\b{re.escape(kw)}\b", lower_title) else 0
            for kw in meta["keywords"]
        )
        if score > best_score:
            best_score = score
            best_cat = cat_key

    return best_cat


def select_category(title: str, use_gemini: bool = True) -> str:
    """Return the best matching category key for the given presentation title."""
    if use_gemini:
        cat = _classify_with_gemini(title)
        if cat in CATEGORY_TEMPLATES:
            return cat
    return _classify_with_keywords(title)


# =============================================================================
# 3. Slide Planning & Text Utilities
# =============================================================================

@dataclass
class SlideSpec:
    """Normalized specification for a single generated content slide."""
    title: str
    key_points: List[str]
    speaker_notes: str
    layout: str
    section_num: int


def split_lead_and_body(point: str) -> Tuple[str, str]:
    """
    Split 'Lead Phrase — Details' or 'Lead Phrase: Details' into (lead, body).
    Returns ('', point) if no lead delimiter is present.
    """
    match = re.match(r"^\s*([^—:\-]{2,60}?)\s*(?:—|:|\s-\s)\s*(.+)$", point.strip())
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return "", point.strip()


def plan_slides(pages: List[dict]) -> List[SlideSpec]:
    """
    Convert input `pages` into SlideSpecs.
    - Reuses layouts freely regardless of how many pages are provided.
    - Splits pages with >5 points into continuation slides to prevent overflow.
    """
    specs: List[SlideSpec] = []
    four_slot_cycle = ["numbered", "cards"]
    cycle_idx = 0

    for section_idx, page in enumerate(pages, start=1):
        raw_title = page.get("title", f"Section {section_idx}")
        points = list(page.get("key_points", []))
        notes = page.get("speaker_notes", "")

        if not points:
            specs.append(SlideSpec(raw_title, [], notes, "numbered", section_idx))
            continue

        chunks = [points[i:i + 5] for i in range(0, len(points), 5)]
        for chunk_idx, chunk in enumerate(chunks):
            slide_title = raw_title if chunk_idx == 0 else f"{raw_title} (cont.)"
            slide_notes = notes if chunk_idx == 0 else ""

            if len(chunk) == 5:
                layout = "panel"
            else:
                layout = four_slot_cycle[cycle_idx % len(four_slot_cycle)]
                cycle_idx += 1

            specs.append(SlideSpec(slide_title, chunk, slide_notes, layout, section_idx))

    return specs


# =============================================================================
# 4. Low-Level Slide & XML Utilities
# =============================================================================

def clone_slide(prs: Presentation, source_slide: Slide) -> Slide:
    """Duplicate a slide within the same Presentation, preserving background & shapes."""
    new_slide = prs.slides.add_slide(source_slide.slide_layout)

    bg_tag = "{http://schemas.openxmlformats.org/presentationml/2006/main}bg"
    src_bg = source_slide._element.cSld.find(bg_tag)
    if src_bg is not None:
        dst_cSld = new_slide._element.cSld
        existing_bg = dst_cSld.find(bg_tag)
        if existing_bg is not None:
            dst_cSld.remove(existing_bg)
        dst_cSld.insert(0, copy.deepcopy(src_bg))

    for shape in source_slide.shapes:
        new_el = copy.deepcopy(shape._element)
        new_slide.shapes._spTree.insert_element_before(new_el, "p:extLst")

    return new_slide


def remove_shape(shape: BaseShape) -> None:
    """Remove a shape cleanly from its parent slide XML."""
    el = shape._element
    if el.getparent() is not None:
        el.getparent().remove(el)


def delete_slides_by_indices(prs: Presentation, indices: List[int]) -> None:
    """Delete slides at the given 0-based indices safely."""
    sldIdLst = prs.slides._sldIdLst
    for idx in sorted(indices, reverse=True):
        sldId = sldIdLst[idx]
        prs.part.drop_rel(sldId.rId)
        sldIdLst.remove(sldId)


def move_slide_to_end(prs: Presentation, index: int) -> None:
    """Move the slide at `index` to the end of the presentation."""
    sldIdLst = prs.slides._sldIdLst
    sldId = sldIdLst[index]
    sldIdLst.remove(sldId)
    sldIdLst.append(sldId)


def set_text_preserving_style(shape: BaseShape, text: str) -> None:
    """Replace text while preserving the first run's exact font, size, and color."""
    tf = shape.text_frame
    p = tf.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for extra_run in p.runs[1:]:
            extra_run.text = ""
    else:
        p.text = text
    for extra_p in tf.paragraphs[1:]:
        extra_p.text = ""


def set_two_run_text(shape: BaseShape, lead: str, body: str, separator: str) -> None:
    """Populate a two-run styled text box (bold colored lead + regular body)."""
    p = shape.text_frame.paragraphs[0]
    runs = p.runs
    if len(runs) >= 2:
        if lead:
            runs[0].text = f"{lead}{separator}"
            runs[1].text = body
        else:
            runs[0].text = ""
            runs[1].text = body
        for extra_run in runs[2:]:
            extra_run.text = ""
    else:
        full_text = f"{lead}{separator}{body}" if lead else body
        set_text_preserving_style(shape, full_text)


# =============================================================================
# 5. Template-Agnostic Shape Detection & Slide Populators
# =============================================================================
def populate_cover_slide(slide: Slide, title: str, subtitle: Optional[str] = None) -> None:
    """
    Update the Cover slide title (and optional subtitle), strip the category
    prefix from the top-left kicker, and remove the bottom-right theme name.
    """
    to_remove: List[BaseShape] = []

    for sh in slide.shapes:
        if sh.shape_type != MSO_SHAPE_TYPE.TEXT_BOX:
            continue
        top = sh.top.inches
        left = sh.left.inches
        txt = sh.text_frame.text.strip()

        if 1.0 <= top <= 1.65 and "RESEARCH PRESENTATION" in txt:
            # Strip "<CATEGORY>  •  " and keep only "RESEARCH PRESENTATION"
            set_text_preserving_style(sh, "RESEARCH PRESENTATION")
        elif 1.7 <= top <= 2.2 and sh.height.inches >= 1.5:
            set_text_preserving_style(sh, title)
        elif subtitle is not None and 4.4 <= top <= 5.0:
            set_text_preserving_style(sh, subtitle)
        elif top >= 6.4 and left >= 7.0:
            # Remove bottom-right theme name (e.g., "Cobalt Slate SaaS")
            to_remove.append(sh)

    for sh in to_remove:
        remove_shape(sh)


def populate_header_and_footer(
    slide: Slide,
    section_num: int,
    slide_title: str,
    page_num: int,
    total_pages: int,
    kicker_label: str,
) -> None:
    """Locate kicker, title, footer brand, and page counter dynamically across all 10 templates."""
    for sh in slide.shapes:
        if sh.shape_type != MSO_SHAPE_TYPE.TEXT_BOX:
            continue
        txt = sh.text_frame.text.strip()
        top = sh.top.inches

        if txt.startswith("SECTION "):
            set_text_preserving_style(sh, f"SECTION {section_num:02d}  •  {kicker_label}")
        elif 0.65 <= top <= 1.15 and sh.width.inches >= 8.0:
            set_text_preserving_style(sh, slide_title)
        elif top >= 6.8 and txt.startswith("Researchable"):
            # Strip "  •  <Category>" from the bottom-left footer
            set_text_preserving_style(sh, "Researchable")
        elif top >= 6.8 and "/" in txt:
            set_text_preserving_style(sh, f"{page_num:02d} / {total_pages:02d}")


def populate_numbered_slide(slide: Slide, points: List[str]) -> None:
    """Populate the 4-row Numbered List slide and remove unused rows/dividers."""
    # Identify numbered badges ("01".."04") sorted top-to-bottom
    num_shapes = sorted(
        [
            sh for sh in slide.shapes
            if sh.has_text_frame and sh.text_frame.text.strip() in {"01", "02", "03", "04"}
        ],
        key=lambda s: s.top.inches,
    )
    body_shapes = sorted(
        [
            sh for sh in slide.shapes
            if sh.has_text_frame and sh.left.inches >= 1.5 and 1.8 <= sh.top.inches <= 6.2
        ],
        key=lambda s: s.top.inches,
    )
    dividers = sorted(
        [
            sh for sh in slide.shapes
            if not sh.has_text_frame and 2.5 <= sh.top.inches <= 5.8 and sh.height.inches <= 0.05
        ],
        key=lambda s: s.top.inches,
    )

    to_remove: List[BaseShape] = []
    for i in range(len(num_shapes)):
        if i < len(points):
            lead, body = split_lead_and_body(points[i])
            set_text_preserving_style(num_shapes[i], f"{i + 1:02d}")
            set_two_run_text(body_shapes[i], lead, body, " — ")
            # Hide divider directly below the last populated row
            if i == len(points) - 1 and i < len(dividers):
                to_remove.append(dividers[i])
        else:
            to_remove.extend([num_shapes[i], body_shapes[i]])
            if i < len(dividers):
                to_remove.append(dividers[i])

    for sh in to_remove:
        remove_shape(sh)


def populate_panel_slide(slide: Slide, points: List[str]) -> None:
    """
    Populate the 5-row Analysis slide. Works for BOTH template variants:
    - Single rounded panel with '◆' bullet text boxes (templates 01-04, 06-07, 09-10)
    - Five individual horizontal strip cards (templates 05, 08)
    """
    # Find the 5 main row text boxes in the content zone, sorted top-to-bottom
    row_texts = sorted(
        [
            sh for sh in slide.shapes
            if sh.has_text_frame and sh.width.inches >= 8.0 and 1.8 <= sh.top.inches <= 6.2
        ],
        key=lambda s: s.top.inches,
    )

    to_remove: List[BaseShape] = []
    for i, text_sh in enumerate(row_texts):
        if i < len(points):
            lead, body = split_lead_and_body(points[i])
            set_two_run_text(text_sh, lead, body, ": ")
        else:
            # Remove the unused text box plus any bullet/strip shapes in the same Y-band
            row_y = text_sh.top.inches
            to_remove.append(text_sh)
            for sh in slide.shapes:
                if sh is text_sh:
                    continue
                # Match small bullet '◆' or individual row strip backgrounds (height < 1.0 in)
                if abs(sh.top.inches - row_y) <= 0.25 and sh.height.inches <= 1.0:
                    to_remove.append(sh)

    for sh in to_remove:
        remove_shape(sh)

def populate_cards_slide(slide: Slide, points: List[str]) -> None:
    """
    Populate the 2x2 Card Grid slide by grouping shapes inside each card's
    bounding box. Uses extracted lead headings only if EVERY point on the
    slide has one; otherwise falls back to uniform 'Key Point 0X' headings.
    """
    # Detect the 4 card background rectangles (approx 5.64 x 2.12 in), sorted row-major
    card_bgs = sorted(
        [
            sh for sh in slide.shapes
            if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
            and 5.0 <= sh.width.inches <= 6.2
            and 1.8 <= sh.height.inches <= 2.5
        ],
        key=lambda s: (round(s.top.inches, 1), round(s.left.inches, 1)),
    )

    # Pre-check all points to decide heading mode uniformly for the entire slide
    parsed_points = [split_lead_and_body(pt) for pt in points]
    all_have_leads = bool(parsed_points) and all(lead for lead, _ in parsed_points)

    to_remove: List[BaseShape] = []
    for i, bg in enumerate(card_bgs):
        x0, y0 = bg.left.inches, bg.top.inches
        x1, y1 = x0 + bg.width.inches, y0 + bg.height.inches

        # Collect all shapes positioned inside this card's bounds
        card_members = [
            sh for sh in slide.shapes
            if sh is not bg
            and x0 - 0.05 <= sh.left.inches <= x1
            and y0 - 0.05 <= sh.top.inches <= y1
        ]

        if i < len(points):
            if all_have_leads:
                heading, body = parsed_points[i]
            else:
                heading = f"Key Point {i + 1:02d}"
                body = points[i].strip()  # Keep the full original text in the body

            for sh in card_members:
                # Only edit TEXT_BOX shapes (skip the small decorative accent bar AUTO_SHAPE)
                if sh.shape_type != MSO_SHAPE_TYPE.TEXT_BOX:
                    continue
                txt = sh.text_frame.text.strip()
                if txt in {"01", "02", "03", "04"}:
                    set_text_preserving_style(sh, f"{i + 1:02d}")
                elif sh.height.inches <= 0.6:
                    set_text_preserving_style(sh, heading)
                else:
                    set_text_preserving_style(sh, body)
        else:
            to_remove.append(bg)
            to_remove.extend(card_members)

    for sh in to_remove:
        remove_shape(sh)
        

# =============================================================================
# 6. Main Presentation Pipeline
# =============================================================================

def create_presentation(
    title: str,
    pages: List[dict],
    templates_dir: str = "Researchable_10_Domain_Templates",
    output_path: str = "presentation.pptx",
    subtitle: Optional[str] = None,
    use_gemini_router: bool = True,
) -> Tuple[str, str]:
    """
    1. Automatically selects the best category template based on `title`.
    2. Fits `title` and `pages` into that template, handling any page count.
    3. Saves the final deck and returns (output_path, selected_category_label).
    """
    category_key = select_category(title, use_gemini=use_gemini_router)
    category_meta = CATEGORY_TEMPLATES[category_key]
    template_dir = Path(templates_dir)
    if not template_dir.is_absolute():
        template_dir = SCRIPT_DIR / template_dir
    template_path = template_dir / category_meta["file"]

    if not template_path.is_file():
        raise FileNotFoundError(f"Template not found: {template_path}")

    prs = Presentation(str(template_path))

    # Step 1: Update Cover slide in place
    populate_cover_slide(prs.slides[TEMPLATE_COVER_IDX], title, subtitle)

    # Step 2: Plan slides (handles fewer, equal, or more pages than template)
    slide_specs = plan_slides(pages)
    total_slides = len(slide_specs) + 2  # Cover + Content slides + Closing

    # Step 3: Clone and populate each content slide
    for idx, spec in enumerate(slide_specs, start=1):
        source_slide = prs.slides[LAYOUT_TO_TEMPLATE_IDX[spec.layout]]
        new_slide = clone_slide(prs, source_slide)

        populate_header_and_footer(
            slide=new_slide,
            section_num=spec.section_num,
            slide_title=spec.title,
            page_num=idx + 1,  # Cover slide is 01
            total_pages=total_slides,
            kicker_label=LAYOUT_KICKERS[spec.layout],
        )

        if spec.layout == "numbered":
            populate_numbered_slide(new_slide, spec.key_points)
        elif spec.layout == "panel":
            populate_panel_slide(new_slide, spec.key_points)
        elif spec.layout == "cards":
            populate_cards_slide(new_slide, spec.key_points)

        if spec.speaker_notes:
            new_slide.notes_slide.notes_text_frame.text = spec.speaker_notes

    # Step 4: Move Closing slide to the end and delete the 3 original sample slides
    move_slide_to_end(prs, TEMPLATE_CLOSING_IDX)
    delete_slides_by_indices(
        prs, [TEMPLATE_NUMBERED_IDX, TEMPLATE_PANEL_IDX, TEMPLATE_CARDS_IDX]
    )

    output_file = Path(output_path)
    if not output_file.is_absolute():
        output_file = PROJECT_DIR / output_file
    prs.save(str(output_file))
    return str(output_file), category_meta["label"]


# =============================================================================
# Example Usage
# =============================================================================

if __name__ == "__main__":
    title = "Grid-Scale Solar Storage & Urban Decarbonization"
    pages = [
        {
            "title": "Core Energy Challenges",
            "key_points": [
                "Intermittency — Solar output drops sharply during evening peak demand.",
                "Grid Congestion — Legacy substations struggle with bi-directional rooftop flows.",
                "Storage Costs — Lithium-ion banks remain expensive for multi-day backup.",
            ],
            "speaker_notes": "Frame the mismatch between solar generation and evening demand.",
        },
        {
            "title": "Systemic Bottlenecks",
            "key_points": [
                "Permitting Delays: Transmission upgrades take years to clear regulatory review.",
                "Mineral Supply: Concentrated refining creates battery price volatility.",
                "Land Use: Utility-scale arrays must avoid displacing arable farmland.",
                "Financing: High upfront capital slows adoption in emerging cities.",
                "Extreme Weather: Heatwaves spike cooling loads while stressing transformers.",
            ],
            "speaker_notes": "Walk through the five structural constraints.",
        },
        {
            "title": "City-Level Action Plan",
            "key_points": [
                "Microgrids — Equip hospitals with islandable solar-plus-storage backups.",
                "Dynamic Tariffs — Reward off-peak EV charging to flatten evening peaks.",
            ],
            "speaker_notes": "Close with two immediate municipal priorities.",
        },
    ]

    out_file, chosen_category = create_presentation(
        title=title,
        pages=pages,
        output_path="presentation.pptx",
    )
    print(f"Selected Category: {chosen_category}")
    print(f"Saved Presentation: {out_file}")