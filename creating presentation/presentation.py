import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os

# --- 1. Define Structured Output Schema for Gemini ---
class ColorTheme(BaseModel):
    bg_hex: str = Field(description="Light slide background hex color, e.g. 'F8FAFC'")
    accent_hex: str = Field(description="Primary accent hex color, e.g. '1D4ED8'")
    title_hex: str = Field(description="Dark title text hex color, e.g. '0F172A'")
    body_hex: str = Field(description="Readable body text hex color, e.g. '334155'")


class DesignedSlide(BaseModel):
    title: str
    key_points: list[str]
    speaker_notes: str


class PresentationDesign(BaseModel):
    subtitle: str = Field(description="A crisp 6-12 word subtitle for the title slide")
    theme: ColorTheme
    slides: list[DesignedSlide]


# --- 2. Helpers ---
def hex_to_rgb(hex_code: str) -> RGBColor:
    cleaned = hex_code.lstrip("#").strip()
    if len(cleaned) != 6:
        cleaned = "1E293B"
    return RGBColor(int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


# --- 3. Call Gemini API to Design & Refine the Deck ---
def design_presentation_with_gemini(
    presentation_title: str, raw_slides: list[dict]
) -> PresentationDesign:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY_2"])

    # Ignore source_urls before sending to Gemini
    cleaned_slides = [
        {
            "title": s["title"],
            "key_points": s["key_points"],
            "speaker_notes": s.get("speaker_notes", ""),
        }
        for s in raw_slides
    ]

    prompt = f"""
    You are an expert presentation designer.
    Presentation Title: {presentation_title}

    Below is the raw slide content in JSON format:
    {json.dumps(cleaned_slides, indent=2)}

    Tasks:
    1. Write a concise, engaging subtitle for the cover slide.
    2. Choose a modern, high-contrast professional color palette (6-character hex codes without '#').
       Keep bg_hex very light and title_hex/body_hex dark for clean readability.
    3. Keep the exact same number of slides and preserve all core facts and speaker notes.
       Lightly polish key_points so they read cleanly on slides without losing meaning.
    4. Do not include any URLs anywhere.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=PresentationDesign,
            temperature=0.3,
        ),
    )

    return response.parsed


# --- 4. Render the .pptx File ---
def build_pptx(
    presentation_title: str,
    design: PresentationDesign,
    output_path: str = "presentation.pptx",
):
    prs = Presentation()
    # Widescreen 16:9
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    bg_color = hex_to_rgb(design.theme.bg_hex)
    accent_color = hex_to_rgb(design.theme.accent_hex)
    title_color = hex_to_rgb(design.theme.title_hex)
    body_color = hex_to_rgb(design.theme.body_hex)

    # ---- Cover Slide ----
    cover = prs.slides.add_slide(blank_layout)
    set_slide_bg(cover, bg_color)

    # Left vertical accent bar
    bar = cover.shapes.add_shape(
        1, Inches(0), Inches(0), Inches(0.45), Inches(7.5)  # 1 = Rectangle
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent_color
    bar.line.fill.background()

    # Main Title
    title_box = cover.shapes.add_textbox(Inches(1.2), Inches(2.2), Inches(11.0), Inches(2.0))
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = presentation_title
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.name = "Calibri"
    p.font.color.rgb = title_color

    # Subtitle
    sub_box = cover.shapes.add_textbox(Inches(1.2), Inches(4.3), Inches(10.5), Inches(1.2))
    stf = sub_box.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = design.subtitle
    sp.font.size = Pt(22)
    sp.font.name = "Calibri"
    sp.font.color.rgb = accent_color

    # ---- Content Slides ----
    for idx, slide_item in enumerate(design.slides, start=1):
        slide = prs.slides.add_slide(blank_layout)
        set_slide_bg(slide, bg_color)

        # Top accent strip
        top_bar = slide.shapes.add_shape(
            1, Inches(0), Inches(0), Inches(13.333), Inches(0.18)
        )
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = accent_color
        top_bar.line.fill.background()

        # Slide Title
        t_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.55), Inches(11.7), Inches(1.0))
        ttf = t_box.text_frame
        ttf.word_wrap = True
        tp = ttf.paragraphs[0]
        tp.text = slide_item.title
        tp.font.size = Pt(30)
        tp.font.bold = True
        tp.font.name = "Calibri"
        tp.font.color.rgb = title_color

        # Divider line under title
        divider = slide.shapes.add_shape(
            1, Inches(0.8), Inches(1.55), Inches(2.2), Inches(0.06)
        )
        divider.fill.solid()
        divider.fill.fore_color.rgb = accent_color
        divider.line.fill.background()

        # Bullet Points
        b_box = slide.shapes.add_textbox(Inches(0.9), Inches(1.95), Inches(11.5), Inches(4.7))
        btf = b_box.text_frame
        btf.word_wrap = True

        for i, point in enumerate(slide_item.key_points):
            bp = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
            bp.text = f"•  {point}"
            bp.font.size = Pt(21)
            bp.font.name = "Calibri"
            bp.font.color.rgb = body_color
            bp.space_after = Pt(18)

        # Slide Number
        num_box = slide.shapes.add_textbox(Inches(12.2), Inches(6.9), Inches(0.8), Inches(0.4))
        np = num_box.text_frame.paragraphs[0]
        np.text = f"{idx}"
        np.font.size = Pt(12)
        np.font.color.rgb = body_color

        # Speaker Notes
        if slide_item.speaker_notes:
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = slide_item.speaker_notes

    prs.save(output_path)
    print(f"Presentation saved successfully to: {output_path}")


# --- 5. Example Usage ---
if __name__ == "__main__":
    presentation_title = "AI-Enhanced Personalized Learning in India"

    slides_data = [
        {
            "title": "AI‑Enhanced Personalized Learning in India – Overview",
            "key_points": [
                "AI tailors content, pace, and feedback to individual learners, promising higher engagement and outcomes.",
                "Global evidence shows adaptive platforms improve retention, yet Indian data remain limited.",
                "Policy support exists (NEP 2020), but infrastructure and evidence gaps persist.",
            ],
            "speaker_notes": "Introduce the audience to the concept of AI‑driven personalization and its relevance for Indian higher education...",
            "source_urls": ["https://www.mdpi.com/2813-4346/4/2/17"],
        },
        # ... pass the rest of your slides list here
    ]

    design = design_presentation_with_gemini(presentation_title, slides_data)
    build_pptx(presentation_title, design, output_path="AI_Personalized_Learning_India.pptx")