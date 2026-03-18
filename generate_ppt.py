from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import pptx.util as util

# ── Colour palette ────────────────────────────────────────────────────
GREEN      = RGBColor(0x00, 0x70, 0x4A)
DARK_GREEN = RGBColor(0x1E, 0x3A, 0x2F)
LIGHT_BG   = RGBColor(0xF5, 0xF5, 0xF0)
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
GREY       = RGBColor(0x55, 0x55, 0x55)
ORANGE     = RGBColor(0xC4, 0x7A, 0x1E)

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_rect(slide, l, t, w, h, fill=None, line=None):
    shape = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.line.fill.background()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, text, l, t, w, h, size=18, bold=False,
             color=None, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tb.word_wrap = True
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color or WHITE
    return tb


def section_header(slide, title, subtitle=""):
    add_rect(slide, 0, 0, 13.33, 7.5, fill=LIGHT_BG)
    add_rect(slide, 0, 0, 0.18, 7.5, fill=GREEN)
    add_rect(slide, 0, 0, 13.33, 1.6, fill=GREEN)
    add_text(slide, title, 0.4, 0.28, 12, 1.0, size=32, bold=True, color=WHITE)
    if subtitle:
        add_text(slide, subtitle, 0.4, 1.1, 12, 0.5, size=14, color=WHITE)


def bullet_card(slide, l, t, w, h, heading, bullets, icon=""):
    add_rect(slide, l, t, w, h, fill=WHITE, line=RGBColor(0xDD, 0xDD, 0xDD))
    heading_text = (icon + " " + heading).strip()
    add_text(slide, heading_text, l+0.15, t+0.12, w-0.3, 0.38,
             size=13, bold=True, color=DARK_GREEN)
    body = "\n".join("* " + b for b in bullets)
    add_text(slide, body, l+0.15, t+0.55, w-0.3, h-0.65, size=11, color=GREY)


# ═══════════════════════════════════════════════════════════════════════
# SLIDE 1 — TITLE
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_rect(s, 0, 0, 13.33, 7.5, fill=DARK_GREEN)
add_rect(s, 0, 5.8, 13.33, 1.7, fill=GREEN)
add_text(s, "Amaris", 1.2, 1.3, 11, 1.2, size=60, bold=True,
         color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, "Dynamic Data Explorer & AI Analyst",
         1.2, 2.55, 11, 0.7, size=22,
         color=RGBColor(0xD4, 0xE9, 0xE2), align=PP_ALIGN.CENTER)
add_text(s,
         "A Streamlit application for interactive nutritional data exploration, "
         "statistical analysis, and AI-powered insights powered by Groq LLM.",
         1.5, 3.3, 10, 1.0, size=15,
         color=RGBColor(0xCC, 0xCC, 0xCC), align=PP_ALIGN.CENTER)
add_text(s,
         "Built with Python  *  Streamlit  *  Groq (LLaMA 3.3-70B)  *  Pandas  *  Matplotlib  *  Plotly",
         1.2, 6.0, 11, 0.6, size=12,
         color=RGBColor(0xA0, 0xD0, 0xB8), align=PP_ALIGN.CENTER)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 2 — PROJECT OVERVIEW
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Project Overview", "What is Amaris and why does it exist?")

add_text(s, "Problem Statement", 0.4, 1.75, 12, 0.45,
         size=15, bold=True, color=DARK_GREEN)
add_text(s,
         "Nutritional CSV datasets contain missing values, inconsistent column naming, and no easy "
         "way for non-technical users to explore or question the data. Amaris solves this with a "
         "zero-code, upload-and-explore interface.",
         0.4, 2.2, 12.5, 0.75, size=13, color=GREY)

cards = [
    ("Data Preview", [
        "Upload one or many CSVs",
        "Search & multi-filter (Calories, Fat, Carbs, Fiber)",
        "Missing data handler (Median / Drop / Keep)",
        "Download filtered results as CSV",
    ]),
    ("Stats & Charts", [
        "Watchlist: Watch Out / Smart Pick / Nutrition Stars",
        "Top/Bottom 5 calorie bar chart",
        "Interactive scatter (any X vs Y axis)",
        "Distribution histogram + item marker",
        "Macro donut chart",
    ]),
    ("AI Analyst", [
        "Chat interface powered by LLaMA 3.3-70B via Groq",
        "Deep analysis: 6-section structured report",
        "Quick question chips for common queries",
        "Full chat history context sent with each query",
    ]),
    ("Data Pipeline", [
        "Auto encoding detection (UTF-8 / UTF-16)",
        "Column name normalisation (strips unit suffixes)",
        "Combined View merges all uploaded files",
        "Session-state cleaned data persists across tabs",
    ]),
]
xs = [0.35, 3.6, 6.85, 10.1]
for i, (heading, bullets) in enumerate(cards):
    bullet_card(s, xs[i], 3.05, 3.0, 4.0, heading, bullets)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 3 — ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Application Architecture", "Module structure and data flow")

# File tree
add_rect(s, 0.35, 1.8, 4.2, 5.5, fill=WHITE, line=RGBColor(0xDD, 0xDD, 0xDD))
add_text(s, "Project Structure", 0.5, 1.9, 4.0, 0.4, size=13, bold=True, color=DARK_GREEN)
tree = (
    "amaris/\n"
    "  app.py               <- entry point\n"
    "  core/\n"
    "    analyzer.py        <- stats, tags, filters\n"
    "    data_loader.py     <- CSV load & clean\n"
    "  services/\n"
    "    llm_service.py     <- Groq API calls\n"
    "  ui/\n"
    "    tab_preview.py     <- Data Preview tab\n"
    "    tab_stats.py       <- Stats & Charts tab\n"
    "    tab_ai.py          <- AI Analyst tab\n"
    "  utils/\n"
    "    helpers.py         <- fuzzy col matching"
)
add_text(s, tree, 0.5, 2.35, 4.0, 4.7, size=10, color=GREY)

# Flow steps
flow_items = [
    ("1. Upload CSV",    "User uploads file(s) via sidebar"),
    ("2. Load & Clean",  "data_loader: encoding detect, col strip, numeric coerce"),
    ("3. Session State", "Cleaned df stored per-file; all tabs share same source"),
    ("4. Render Tabs",   "tab_preview / tab_stats / tab_ai each receive current_df"),
    ("5. LLM Calls",     "llm_service.py proxies Groq API (opt-in via API key)"),
]
for i, (title, body) in enumerate(flow_items):
    y = 1.85 + i * 1.04
    add_rect(s, 5.0, y, 3.5, 0.88, fill=WHITE, line=GREEN)
    add_text(s, title, 5.1, y+0.05, 3.3, 0.3, size=12, bold=True, color=GREEN)
    add_text(s, body,  5.1, y+0.35, 3.3, 0.5, size=10, color=GREY)
    if i < 4:
        add_text(s, "v", 6.6, y+0.88, 0.5, 0.2, size=11, color=GREEN, align=PP_ALIGN.CENTER)

# Key helpers
add_rect(s, 9.2, 1.8, 3.8, 5.5, fill=WHITE, line=RGBColor(0xDD, 0xDD, 0xDD))
add_text(s, "Key Helpers", 9.35, 1.9, 3.5, 0.4, size=13, bold=True, color=DARK_GREEN)
helpers = [
    ("get_column_safely()",
     "Fuzzy keyword match on col names -- handles Calories / cals / Calories(kcal) uniformly"),
    ("generate_dietary_tags()",
     "Vectorised pandas masks produce Dietary Profile labels (High Protein, Low Calorie, Keto...)"),
    ("get_missing_data_report()",
     "Returns per-column missing counts + list of affected row indices"),
    ("_normalize_col_names()",
     "Strips unit suffixes (g)/(mg)/(kcal) before concat so datasets merge without duplicate cols"),
]
y = 2.35
for name, desc in helpers:
    add_text(s, name, 9.35, y, 3.5, 0.28, size=11, bold=True, color=GREEN)
    add_text(s, desc, 9.35, y+0.28, 3.5, 0.45, size=10, color=GREY)
    y += 0.82

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 4 — HOW TO RUN
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "How to Run", "Prerequisites  *  Installation  *  Launch")

steps = [
    ("1  Prerequisites",
     "Python 3.10+\npip\nInternet connection (for Groq API)"),
    ("2  Clone & Install",
     "git clone <repo-url>\ncd amaris\npip install -r requirements.txt"),
    ("3  Launch",
     "streamlit run app.py\n\nApp opens at http://localhost:8501"),
    ("4  Get Groq API Key (Optional)",
     "Visit console.groq.com/keys\nCreate API Key (free tier)\nPaste into sidebar input\nEnables AI Analyst tab"),
    ("5  Upload Data",
     "Click Upload CSV files in sidebar\nSupports multiple files at once\nCombined View auto-merges datasets"),
]
positions = [
    (0.35, 1.85), (3.5, 1.85), (6.65, 1.85),
    (0.35, 4.55), (3.5, 4.55),
]
for i, (title, body) in enumerate(steps):
    x, y = positions[i]
    add_rect(s, x, y, 2.9, 2.45, fill=WHITE, line=GREEN)
    add_text(s, title, x+0.15, y+0.12, 2.6, 0.38, size=13, bold=True, color=GREEN)
    add_text(s, body,  x+0.15, y+0.55, 2.6, 1.8,  size=11, color=GREY)

add_text(s,
         "requirements.txt includes: streamlit  *  pandas  *  numpy  *  matplotlib  *  plotly  *  groq  *  python-pptx",
         0.35, 6.95, 12.6, 0.4, size=11, color=GREY, align=PP_ALIGN.CENTER)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 5 — KEY DESIGN DECISIONS
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Key Design Decisions", "Choices that shaped the implementation")

decisions = [
    ("Session State for Clean Data", [
        "st.session_state['cleaned_<file>'] stores user-cleaned df",
        "All 3 tabs share the same cleaned version automatically",
        "Revert button restores original without page reload",
    ]),
    ("Numeric IDs for LLM JSON Keys", [
        "Item names as JSON keys caused silent failures (LLM modified them)",
        "Switched to '0', '1', '2'... as stable keys",
        "id_to_label map broadcasts results back to all matching rows",
    ]),
    ("Fuzzy Column Matching", [
        "Datasets use Calories / cals / Calories(kcal) interchangeably",
        "get_column_safely(df, keywords) centralises all matching",
        "Prevents brittle hardcoded column references throughout app",
    ]),
    ("Inner Tabs for Stats", [
        "Single tab with 4 inner tabs: Watchlist / Rankings / Compare / Inspector",
        "Eliminates need to scroll through a long page of charts",
        "Each inner tab is focused and fast to navigate",
    ]),
    ("Column Name Normalisation", [
        "pd.concat produced duplicates: 'protein' vs 'protein(g)'",
        "_normalize_col_names() strips (g)/(mg)/(kcal) before merge",
        "Ensures Combined View works across different CSV formats",
    ]),
    ("Median as Default Missing Handler", [
        "LLM estimation removed after reliability issues",
        "Median fill is statistically sound, fast, no API key needed",
        "User keeps full control: Median / Keep N/A / Drop rows",
    ]),
]
xs3 = [0.35, 4.55, 8.75, 0.35, 4.55, 8.75]
ys3 = [1.8,  1.8,  1.8,  4.55, 4.55, 4.55]
for i, (title, bullets) in enumerate(decisions):
    bullet_card(s, xs3[i], ys3[i], 3.9, 2.55, title, bullets)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 6 — TRADE-OFFS
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Trade-offs & Limitations", "Conscious compromises made during development")

tradeoffs = [
    ("Groq Free Tier Limits", ORANGE,
     "Decision: Use Groq free tier (LLaMA 3.3-70B) for zero cost.\n"
     "Trade-off: Rate limits (~30 req/min) can throttle large datasets. "
     "Batching (25 items/call) mitigates this but adds latency."),
    ("Streamlit Re-run Model", ORANGE,
     "Decision: Rely on Streamlit full-page re-run model.\n"
     "Trade-off: Every interaction triggers a full script re-run. "
     "Mitigated with session_state caching but can feel slow on large datasets."),
    ("In-Memory Only", ORANGE,
     "Decision: No database or file persistence.\n"
     "Trade-off: Data is lost on page refresh. Acceptable for a demo/analysis "
     "tool; production would need a backend store."),
    ("Fuzzy Column Matching", ORANGE,
     "Decision: Keyword-based column detection instead of strict naming.\n"
     "Trade-off: Works for standard nutrition CSVs but may mis-identify "
     "columns in unusual datasets (e.g. 'fat content')."),
    ("Single-User Design", ORANGE,
     "Decision: Session state is per-browser-session, no multi-user support.\n"
     "Trade-off: Suitable for individual analysis; shared deployment would "
     "need authentication and per-user state isolation."),
    ("LLM Estimation Removed", GREEN,
     "Decision: Removed LLM-based missing value imputation.\n"
     "Trade-off: Loses contextual intelligence but gains reliability. "
     "Median fill is deterministic and reproducible -- better for data integrity."),
]
xs4 = [0.35, 4.55, 8.75, 0.35, 4.55, 8.75]
ys4 = [1.8,  1.8,  1.8,  4.55, 4.55, 4.55]
for i, (title, col, body) in enumerate(tradeoffs):
    add_rect(s, xs4[i], ys4[i], 3.9, 2.55, fill=WHITE, line=col)
    add_text(s, title, xs4[i]+0.15, ys4[i]+0.12, 3.6, 0.38, size=12, bold=True, color=col)
    add_text(s, body,  xs4[i]+0.15, ys4[i]+0.55, 3.6, 1.9,  size=10, color=GREY)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 7 — FEATURES DEEP DIVE
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Features Deep Dive", "Data Preview  *  Stats & Charts  *  AI Analyst")

for col_i, (tab_name, color, items) in enumerate([
    ("Data Preview", GREEN, [
        "Type badge (Drinks / Food / Dataset)",
        "Full-width search by item name",
        "4-column filter: Calories, Fat, Carbs, Fiber",
        "Dietary Profile multi-select filter",
        "Row count badge + active filter count",
        "Download filtered CSV",
        "Missing data panel with 3 fix strategies",
        "Revert to original data button",
    ]),
    ("Stats & Charts", DARK_GREEN, [
        "Watchlist: Watch Out / Smart Pick / Stars",
        "Top 5 highest + Bottom 5 lowest calorie bar",
        "Scatter plot: dynamic X/Y axis selection",
        "Distribution histogram + selected item marker",
        "Macro donut chart (Fat/Carbs/Protein/Fiber)",
        "Best protein efficiency metric",
        "Highest sodium & carb watchlist items",
        "All charts respect cleaned session state",
    ]),
    ("AI Analyst", ORANGE, [
        "Powered by LLaMA 3.3-70B via Groq API",
        "6-section deep analysis report on demand",
        "Quick question chips (6 preset queries)",
        "Free-form chat input",
        "Full conversation history sent as context",
        "Structured JSON data format for accuracy",
        "Stratified sampling for large datasets",
        "Column unit metadata included in prompt",
    ]),
]):
    x = 0.35 + col_i * 4.33
    add_rect(s, x, 1.75, 4.1, 5.55, fill=WHITE, line=color)
    add_rect(s, x, 1.75, 4.1, 0.5, fill=color)
    add_text(s, tab_name, x+0.15, 1.8, 3.8, 0.4, size=13, bold=True, color=WHITE)
    body = "\n".join("* " + it for it in items)
    add_text(s, body, x+0.15, 2.35, 3.8, 4.85, size=10.5, color=GREY)

# ═══════════════════════════════════════════════════════════════════════
# SLIDE 8 — CLOSING
# ═══════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_rect(s, 0, 0, 13.33, 7.5, fill=DARK_GREEN)
add_rect(s, 0, 5.8, 13.33, 1.7, fill=GREEN)
add_text(s, "Thank You", 1.2, 1.5, 11, 1.2, size=52, bold=True,
         color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, "Questions & Demo", 1.2, 2.75, 11, 0.7, size=24,
         color=RGBColor(0xD4, 0xE9, 0xE2), align=PP_ALIGN.CENTER)

summary_lines = [
    "Upload any CSV -- auto-cleans, auto-labels, auto-merges",
    "Interactive filters, search, and downloadable results",
    "Statistical charts built for nutritional insight",
    "AI-powered Q&A and deep analysis via Groq",
    "Missing data handled transparently, user stays in control",
]
add_text(s, "\n".join(summary_lines), 2.5, 3.55, 8.5, 2.0, size=14,
         color=RGBColor(0xCC, 0xCC, 0xCC), align=PP_ALIGN.CENTER)
add_text(s, "streamlit run app.py", 4.5, 6.1, 4.5, 0.5, size=13,
         color=RGBColor(0xA0, 0xD0, 0xB8), align=PP_ALIGN.CENTER)

# ── Save ──────────────────────────────────────────────────────────────
out = "Amaris_Documentation.pptx"
prs.save(out)
print("Saved:", out)
