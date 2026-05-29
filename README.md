# Ananya Premium Almanac (Streamlit)

This is a small Streamlit app that composes a personalized PDF "visual almanac" by combining:

- a local PDF styling library in `styling_library/`
- an LLM (Google Gemini / generative AI) for analysis and guidance
- live images fetched from Pexels
- order persistence to a Supabase `customer_orders` table

Quick start

1. Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in real API keys (do not commit keys):

```bash
cp .env.example .env
# edit .env and add your keys
```

3. Run the app:

```bash
streamlit run app.py
```

Notes

- The app reads `GOOGLE_API_KEY`, `PEXELS_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, and `ADMIN_PASSWORD` from the environment.
- If keys are missing the app will continue to run with safe fallbacks but AI/image/Supabase features will be disabled.
- The `styling_library/` folder should contain PDF files used as extra context; the app reads the first few pages from each.

Security

- Never commit real API keys to the repo. Use a `.env` file or your platform's secret storage.

Troubleshooting

- If the app raises syntax errors after edits, run `python -m pip install -r requirements.txt` then `streamlit run app.py` to see real-time errors in the terminal/browser.
