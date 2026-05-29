## Quick orientation for AI coding agents

This repo is a small Streamlit app (`app.py`) that composes a boutique PDF "visual almanac" by combining:
- a local PDF library (`styling_library/`) used as text context
- a Google Gemini model (`google.generativeai`) for guidance
- live images fetched from Pexels (via `fetch_image_from_internet`) and embedded with ReportLab
- a Supabase table `customer_orders` for persisting orders

Focus on these key files and symbols when making changes:
- `app.py` — main app and single entrypoint. Important functions: `load_massive_admin_library()`, `fetch_image_from_internet()`, and the PDF-build flow that builds `story` with ReportLab.
- `styling_library/` — drop local PDF books here; `load_massive_admin_library` reads up to 100 files and extracts the first 5 pages of each.

Environment & runtime notes (critical)
- API keys are currently hard-coded placeholders in `app.py`: `GOOGLE_API_KEY`, `PEXELS_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`. Prefer using environment variables and a `.env` loader.
- Supabase table used: `customer_orders`. Code expects columns at minimum: `customer_name`, `customer_email`, `payment_id`, and uses `created_at` when ordering.
- Admin password for sidebar access is the literal string `admin123` in `app.py` — this is an explicit behavior to be aware of when automating tests or changing UI logic.

How to run locally (developer workflow)
- Create a Python venv, install dependencies, then run Streamlit from the project root.
  Example (zsh):
  ```bash
  python -m venv .venv
  source .venv/bin/activate
  pip install streamlit pypdf reportlab pillow requests supabase
  export GOOGLE_API_KEY="<your-gemini-key>"
  export PEXELS_API_KEY="<your-pexels-key>"
  export SUPABASE_URL="<your-supabase-url>"
  export SUPABASE_KEY="<your-supabase-key>"
  streamlit run app.py
  ```

Common patterns and expectations
- Image fetch: `fetch_image_from_internet(search_query)` returns a ReportLab `Image` on success or a small `Paragraph` fallback. It expects the Pexels API path/query to be provided (the function currently builds the URL with `f"https://pexels.com{search_query}&per_page=1"`). When changing search-term flow, confirm the expected shape of `search_query` (path vs free-text).
- AI prompt → exact-term parsing: the app expects the Gemini response to include lines like `TERM_YOGA: ...` and parses them verbatim; downstream image fetch relies on that exact format.
- PDF generation: uses ReportLab `SimpleDocTemplate` + `Paragraph` styles. Colors and typography are defined inline in `app.py`.

Known issues / gotchas (actionable and reproducible)
- Syntax/formatting problem: near the PDF build section the code contains several statements concatenated on a single line (starting at the `ai_paragraphs = main_body_text.split("\n\n")` area). This will raise a SyntaxError at runtime. If you edit behavior in the PDF flow, re-run `streamlit run app.py` to catch this quickly.
- Pexels URL builder is fragile: if the AI outputs plain search terms (e.g. `yoga tree pose`) the current `fetch_image_from_internet` will not construct a valid Pexels API path. Either normalize AI outputs into a query path like `/search?query=yoga+tree+pose` or switch to Pexels official API endpoints.
- Credentials are in-code placeholders. Do not commit real keys. Prefer env vars and update `app.py` to read from `os.environ`.

Debugging tips
- First smoke test: run `streamlit run app.py` — errors surface quickly in the browser/terminal.
- Use small uploads and a dummy `styling_library/` PDF to speed up `load_massive_admin_library()` during iteration.
- To inspect the Gemini output format, log `ai_text` immediately after `response = model.generate_content(...)` to confirm the `TERM_*` lines.

What to change safely
- Convert hard-coded keys to environment variables and add a minimal `requirements.txt`.
- Fix the concatenated-line block in the PDF/story assembly (split into properly indented for-loop and Table creation).
- Harden `fetch_image_from_internet` to accept free-text terms or update the prompt so AI outputs Pexels-style paths.

If you need extra context or want me to patch the app to (a) fix the syntax block, (b) switch to env vars, or (c) add a `requirements.txt`, tell me which item to do first.

— End of instructions —
