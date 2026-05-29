import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader
import requests
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
import os
import io
from urllib.parse import quote_plus

import streamlit as st
import requests
from pypdf import PdfReader
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

try:
    import google.generativeai as genai
except Exception:
    genai = None

try:
    from supabase import create_client
except Exception:
    create_client = None

# Read secrets from env
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "PASTE_YOUR_ACTUAL_GEMINI_KEY_HERE")
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "PASTE_YOUR_FREE_PEXELS_API_KEY_HERE")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "PASTE_YOUR_SUPABASE_PROJECT_URL_HERE")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "PASTE_YOUR_SUPABASE_ANON_KEY_HERE")

# Admin password should be provided via environment variable for security.
# If not provided the app will fallback to the legacy default but will show a warning.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

# Lazy clients
_model = None
_supabase = None


def get_model():
    global _model
    if _model is None and genai is not None:
        try:
            genai.configure(api_key=GOOGLE_API_KEY)
            _model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception:
            _model = None
    return _model


def get_supabase():
    global _supabase
    if _supabase is None and create_client is not None:
        try:
            if SUPABASE_URL and SUPABASE_KEY and not SUPABASE_URL.startswith("PASTE_"):
                _supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
            else:
                _supabase = None
        except Exception:
            _supabase = None
    return _supabase


def fetch_image_from_internet(search_query):
    if not PEXELS_API_KEY or PEXELS_API_KEY.startswith("PASTE_"):
        return Paragraph(f"<b>[Visual: {search_query}]</b>", ParagraphStyle("P", fontName="Helvetica", fontSize=8))

    headers = {"Authorization": PEXELS_API_KEY}
    try:
        if isinstance(search_query, str) and search_query.startswith("/"):
            url = f"https://pexels.com{search_query}&per_page=1"
            resp = requests.get(url, headers=headers, timeout=10)
            data = resp.json()
        else:
            q = quote_plus(str(search_query))
            url = f"https://api.pexels.com/v1/search?query={q}&per_page=1"
            resp = requests.get(url, headers=headers, timeout=10)
            data = resp.json()

        if isinstance(data, dict) and "photos" in data and len(data["photos"]) > 0:
            img_src = data["photos"][0].get("src", {})
            img_url = img_src.get("medium") or img_src.get("original")
            if img_url:
                img_data = requests.get(img_url, timeout=10).content
                return RLImage(io.BytesIO(img_data), width=75, height=75)
    except Exception:
        pass

    return Paragraph(f"<b>[Visual: {search_query}]</b>", ParagraphStyle("P", fontName="Helvetica", fontSize=8))


def load_massive_admin_library(max_books: int = 100, pages_per_book: int = 5) -> str:
    combined_knowledge = ""
    folder_name = "styling_library"
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
        return combined_knowledge

    book_files = [f for f in os.listdir(folder_name) if f.lower().endswith(".pdf")]
    for book in book_files[:max_books]:
        try:
            reader = PdfReader(os.path.join(folder_name, book))
            for page in reader.pages[:pages_per_book]:
                text = page.extract_text()
                if text:
                    combined_knowledge += text + "\n"
        except Exception:
            continue
    return combined_knowledge


st.set_page_config(page_title="Ananya Luxury Studio", page_icon="✨", layout="centered")
st.sidebar.header("🛠️ Master Administrative Controls")

if "razorpay_link" not in st.session_state:
    st.session_state["razorpay_link"] = "https://rzp.io"

updated_link = st.sidebar.text_input("Edit Active Razorpay Payment Link:", value=st.session_state["razorpay_link"])
st.session_state["razorpay_link"] = updated_link

library_count = len([f for f in os.listdir("styling_library") if f.lower().endswith(".pdf")]) if os.path.exists("styling_library") else 0
st.sidebar.metric(label="Books Processed in Folder", value=f"{library_count} / 100")
st.sidebar.markdown("---")

st.sidebar.subheader("📊 Internal Business Database")
admin_password = st.sidebar.text_input("Enter Admin Password to View Orders:", type="password")

# Warn when using the insecure default admin password so developers will set an env var.
if ADMIN_PASSWORD == "admin123":
    st.sidebar.warning("ADMIN_PASSWORD not set; running with the default password. Set ADMIN_PASSWORD in environment for production.")

if admin_password == ADMIN_PASSWORD:
    sb = get_supabase()
    if sb is None:
        st.sidebar.warning("No Supabase client configured. Set SUPABASE_URL and SUPABASE_KEY to enable order history.")
    else:
        try:
            response = sb.table("customer_orders").select("*").order("created_at", desc=True).execute()
            orders_data = response.data
            if orders_data:
                st.sidebar.dataframe(orders_data, use_container_width=True)
            else:
                st.sidebar.info("No sales transactions logged inside the database yet.")
        except Exception as e:
            st.sidebar.error(f"Database sync notice: {e}")

st.title("🪞 Ananya Premium Almanac Generator")
st.write("Automatically downloads live reference photos from the internet matching your custom library rules.")
st.divider()

name = st.text_input("Customer Full Name:")
email = st.text_input("Customer Email Address:")
uploaded_photo = st.file_uploader("Upload portrait photo for frame mapping:", type=["jpg", "jpeg", "png"])

st.subheader("Step 2: Secure Payment Processing")
st.markdown(f"**[👉 Click Here to Securely Pay ₹1,500 via UPI/Cards]({st.session_state['razorpay_link']})**")
payment_id = st.text_input("Paste Verified Razorpay Payment Reference:")

st.divider()


def build_pdf_and_return_bytes(name: str, ai_text: str, images: dict) -> bytes:
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=50, bottomMargin=50)
    story = []

    ANTIQUE_VIOLET = colors.HexColor("#786181")
    DUSTY_ROSE = colors.HexColor("#b05e76")
    BLUSH_WHITE = colors.HexColor("#dcbfd1")
    BODY_TEXT = colors.HexColor("#2C2C2C")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("T", fontName="Times-Bold", fontSize=26, textColor=ANTIQUE_VIOLET, alignment=1, spaceAfter=5)
    sub_style = ParagraphStyle("S", fontName="Times-Italic", fontSize=12, textColor=DUSTY_ROSE, alignment=1, spaceAfter=18)
    heading_style = ParagraphStyle("H", fontName="Times-Bold", fontSize=14, textColor=ANTIQUE_VIOLET, spaceBefore=10, spaceAfter=12)
    body_style = ParagraphStyle("B", fontName="Helvetica", fontSize=10.5, textColor=BODY_TEXT, leading=17, spaceAfter=12)

    story.append(Paragraph("ANANYA BESPOKE ALMANAC", title_style))
    story.append(Paragraph(f"Personalized Visual Almanac for {name}", sub_style))
    story.append(Spacer(1, 12))

    main_body_text = ai_text.split("TERM_YOGA")[0]
    for para in [p.strip() for p in main_body_text.split("\n\n") if p.strip()]:
        story.append(Paragraph(para, body_style))
        story.append(Spacer(1, 10))

    story.append(Paragraph("II. LIVE VISUAL PORTFOLIO (AUTODOWNLOADED FROM WEB)", heading_style))

    wardrobe_inner = Table([[images['c1'], images['c2'], images['c3'], images['c4'], images['c5']]], colWidths=[60] * 5)

    table_data = [
        [
            Paragraph("Category Type", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
            Paragraph("Live Internet AI Fetched Image", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
            Paragraph("Search Optimization Term", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
        ],
        [Paragraph("Holistic Posture", body_style), images['yoga'], Paragraph(images.get('yoga_q', ''), body_style)],
        [Paragraph("Face Type Haircut", body_style), images['hair'], Paragraph(images.get('hair_q', ''), body_style)],
        [Paragraph("Premium Wardrobe Portfolio (5)", body_style), wardrobe_inner, Paragraph("Curated Indian & Western Silhouette Grid", body_style)],
    ]

    styling_table = Table(table_data, colWidths=[140, 320, 100])
    styling_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ANTIQUE_VIOLET),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, BLUSH_WHITE),
                ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#FDFDFD")),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    story.append(styling_table)

    doc.build(story)
    return pdf_buffer.getvalue()


if st.button("Compile Visual E-Book Manual") and uploaded_photo and payment_id:
    with st.spinner("⚡ Fetching real-time visual assets and logging transaction credentials..."):
        try:
            sb = get_supabase()
            if sb:
                try:
                    sb.table("customer_orders").insert({"customer_name": name, "customer_email": email, "payment_id": payment_id}).execute()
                except Exception as e:
                    st.warning(f"Could not write order to Supabase: {e}")

            img = Image.open(uploaded_photo)
            master_book_context = load_massive_admin_library()

            model = get_model()
            if model is None:
                st.warning("No Gemini model configured. Using fallback content for PDF generation.")
                ai_text = ("Fallback analysis text.\n\n" * 3) + (
                    "TERM_YOGA: yoga tree pose\nTERM_HAIR: bob haircut\nCLOTHING1: anarkali suit\nCLOTHING2: silk saree\nCLOTHING3: straight kurta\nCLOTHING4: floral dress\nCLOTHING5: pantsuit women"
                )
            else:
                try:
                    response = model.generate_content([f"Analyze portrait for {name}\nContext:{master_book_context}", img])
                    ai_text = getattr(response, "text", "") or str(response)
                except Exception as e:
                    st.warning(f"Gemini call failed: {e}")
                    ai_text = ("Fallback analysis text.\n\n" * 3) + (
                        "TERM_YOGA: yoga tree pose\nTERM_HAIR: bob haircut\nCLOTHING1: anarkali suit\nCLOTHING2: silk saree\nCLOTHING3: straight kurta\nCLOTHING4: floral dress\nCLOTHING5: pantsuit women"
                    )

            yoga_q = hair_q = None
            c1 = c2 = c3 = c4 = c5 = None
            for line in ai_text.splitlines():
                if line.startswith("TERM_YOGA:"):
                    yoga_q = line.split("TERM_YOGA:", 1)[1].strip()
                if line.startswith("TERM_HAIR:"):
                    hair_q = line.split("TERM_HAIR:", 1)[1].strip()
                if line.startswith("CLOTHING1:"):
                    c1 = line.split("CLOTHING1:", 1)[1].strip()
                if line.startswith("CLOTHING2:"):
                    c2 = line.split("CLOTHING2:", 1)[1].strip()
                if line.startswith("CLOTHING3:"):
                    c3 = line.split("CLOTHING3:", 1)[1].strip()
                if line.startswith("CLOTHING4:"):
                    c4 = line.split("CLOTHING4:", 1)[1].strip()
                if line.startswith("CLOTHING5:"):
                    c5 = line.split("CLOTHING5:", 1)[1].strip()

            yoga_q = yoga_q or "yoga tree pose"
            hair_q = hair_q or "braid hairstyle"
            c1 = c1 or "anarkali suit"
            c2 = c2 or "silk saree"
            c3 = c3 or "straight kurta"
            c4 = c4 or "floral dress"
            c5 = c5 or "pantsuit women"

            images = {
                "yoga": fetch_image_from_internet(yoga_q),
                "hair": fetch_image_from_internet(hair_q),
                "c1": fetch_image_from_internet(c1),
                "c2": fetch_image_from_internet(c2),
                "c3": fetch_image_from_internet(c3),
                "c4": fetch_image_from_internet(c4),
                "c5": fetch_image_from_internet(c5),
                "yoga_q": yoga_q,
                "hair_q": hair_q,
            }

            pdf_bytes = build_pdf_and_return_bytes(name or "Customer", ai_text, images)

            st.balloons()
            st.success("🎉 High-aesthetic visual e-book successfully compiled using live internet assets!")
            st.download_button(label="📥 Download Custom E-Book Portfolio (PDF)", data=pdf_bytes, file_name=f"Ananya_Visual_Portfolio_{name or 'customer'}.pdf", mime="application/pdf")

        except Exception as e:
            st.error(f"Processing structural layout error: {e}")
            st.session_state["razorpay_link"] = updated_link

            library_count = len([f for f in os.listdir("styling_library") if f.lower().endswith(".pdf")]) if os.path.exists("styling_library") else 0
            st.sidebar.metric(label="Books Processed in Folder", value=f"{library_count} / 100")
            st.sidebar.markdown("---")

            st.sidebar.subheader("📊 Internal Business Database")
            admin_password = st.sidebar.text_input("Enter Admin Password to View Orders:", type="password")

            if admin_password == "admin123":
                sb = get_supabase()
                if sb is None:
                    st.sidebar.warning("No Supabase client configured. Set SUPABASE_URL and SUPABASE_KEY to enable order history.")
                else:
                    try:
                        response = sb.table("customer_orders").select("*").order("created_at", desc=True).execute()
                        orders_data = response.data
                        if orders_data:
                            st.sidebar.dataframe(orders_data, use_container_width=True)
                        else:
                            st.sidebar.info("No sales transactions logged inside the database yet.")
                    except Exception as e:
                        st.sidebar.error(f"Database sync notice: {e}")

            st.title("🪞 Ananya Premium Almanac Generator")
            st.write("Automatically downloads live reference photos from the internet matching your custom library rules.")
            st.divider()

            name = st.text_input("Customer Full Name:")
            email = st.text_input("Customer Email Address:")
            uploaded_photo = st.file_uploader("Upload portrait photo for frame mapping:", type=["jpg", "jpeg", "png"])

            st.subheader("Step 2: Secure Payment Processing")
            st.markdown(f"**[👉 Click Here to Securely Pay ₹1,500 via UPI/Cards]({st.session_state['razorpay_link']})**")
            payment_id = st.text_input("Paste Verified Razorpay Payment Reference:")

            st.divider()


            def build_pdf_and_return_bytes(name: str, ai_text: str, images: dict) -> bytes:
                pdf_buffer = io.BytesIO()
                doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=50, bottomMargin=50)
                story = []

                ANTIQUE_VIOLET = colors.HexColor("#786181")
                DUSTY_ROSE = colors.HexColor("#b05e76")
                BLUSH_WHITE = colors.HexColor("#dcbfd1")
                BODY_TEXT = colors.HexColor("#2C2C2C")

                styles = getSampleStyleSheet()
                title_style = ParagraphStyle("T", fontName="Times-Bold", fontSize=26, textColor=ANTIQUE_VIOLET, alignment=1, spaceAfter=5)
                sub_style = ParagraphStyle("S", fontName="Times-Italic", fontSize=12, textColor=DUSTY_ROSE, alignment=1, spaceAfter=18)
                heading_style = ParagraphStyle("H", fontName="Times-Bold", fontSize=14, textColor=ANTIQUE_VIOLET, spaceBefore=10, spaceAfter=12)
                body_style = ParagraphStyle("B", fontName="Helvetica", fontSize=10.5, textColor=BODY_TEXT, leading=17, spaceAfter=12)

                story.append(Paragraph("ANANYA BESPOKE ALMANAC", title_style))
                story.append(Paragraph(f"Personalized Visual Almanac for {name}", sub_style))
                story.append(Spacer(1, 12))

                main_body_text = ai_text.split("TERM_YOGA")[0]
                for para in [p.strip() for p in main_body_text.split("\n\n") if p.strip()]:
                    story.append(Paragraph(para, body_style))
                    story.append(Spacer(1, 10))

                story.append(Paragraph("II. LIVE VISUAL PORTFOLIO (AUTODOWNLOADED FROM WEB)", heading_style))

                wardrobe_inner = Table([[images['c1'], images['c2'], images['c3'], images['c4'], images['c5']]], colWidths=[60] * 5)

                table_data = [
                    [
                        Paragraph("Category Type", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
                        Paragraph("Live Internet AI Fetched Image", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
                        Paragraph("Search Optimization Term", ParagraphStyle("W", fontName="Helvetica-Bold", fontSize=10, textColor=colors.white)),
                    ],
                    [Paragraph("Holistic Posture", body_style), images['yoga'], Paragraph(images.get('yoga_q', ''), body_style)],
                    [Paragraph("Face Type Haircut", body_style), images['hair'], Paragraph(images.get('hair_q', ''), body_style)],
                    [Paragraph("Premium Wardrobe Portfolio (5)", body_style), wardrobe_inner, Paragraph("Curated Indian & Western Silhouette Grid", body_style)],
                ]

                styling_table = Table(table_data, colWidths=[140, 320, 100])
                styling_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), ANTIQUE_VIOLET),
                            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("GRID", (0, 0), (-1, -1), 0.5, BLUSH_WHITE),
                            ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#FDFDFD")),
                            ("TOPPADDING", (0, 0), (-1, -1), 10),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                        ]
                    )
                )

                story.append(styling_table)

                doc.build(story)
                return pdf_buffer.getvalue()


            if st.button("Compile Visual E-Book Manual") and uploaded_photo and payment_id:
                with st.spinner("⚡ Fetching real-time visual assets and logging transaction credentials..."):
                    try:
                        sb = get_supabase()
                        if sb:
                            try:
                                sb.table("customer_orders").insert({"customer_name": name, "customer_email": email, "payment_id": payment_id}).execute()
                            except Exception as e:
                                st.warning(f"Could not write order to Supabase: {e}")

                        img = Image.open(uploaded_photo)
                        master_book_context = load_massive_admin_library()

                        model = get_model()
                        if model is None:
                            st.warning("No Gemini model configured. Using fallback content for PDF generation.")
                            ai_text = ("Fallback analysis text.\n\n" * 3) + (
                                "TERM_YOGA: yoga tree pose\nTERM_HAIR: bob haircut\nCLOTHING1: anarkali suit\nCLOTHING2: silk saree\nCLOTHING3: straight kurta\nCLOTHING4: floral dress\nCLOTHING5: pantsuit women"
                            )
                        else:
                            try:
                                response = model.generate_content([f"Analyze portrait for {name}\nContext:{master_book_context}", img])
                                ai_text = getattr(response, "text", "") or str(response)
                            except Exception as e:
                                st.warning(f"Gemini call failed: {e}")
                                ai_text = ("Fallback analysis text.\n\n" * 3) + (
                                    "TERM_YOGA: yoga tree pose\nTERM_HAIR: bob haircut\nCLOTHING1: anarkali suit\nCLOTHING2: silk saree\nCLOTHING3: straight kurta\nCLOTHING4: floral dress\nCLOTHING5: pantsuit women"
                                )

                        yoga_q = hair_q = None
                        c1 = c2 = c3 = c4 = c5 = None
                        for line in ai_text.splitlines():
                            if line.startswith("TERM_YOGA:"):
                                yoga_q = line.split("TERM_YOGA:", 1)[1].strip()
                            if line.startswith("TERM_HAIR:"):
                                hair_q = line.split("TERM_HAIR:", 1)[1].strip()
                            if line.startswith("CLOTHING1:"):
                                c1 = line.split("CLOTHING1:", 1)[1].strip()
                            if line.startswith("CLOTHING2:"):
                                c2 = line.split("CLOTHING2:", 1)[1].strip()
                            if line.startswith("CLOTHING3:"):
                                c3 = line.split("CLOTHING3:", 1)[1].strip()
                            if line.startswith("CLOTHING4:"):
                                c4 = line.split("CLOTHING4:", 1)[1].strip()
                            if line.startswith("CLOTHING5:"):
                                c5 = line.split("CLOTHING5:", 1)[1].strip()

                        yoga_q = yoga_q or "yoga tree pose"
                        hair_q = hair_q or "braid hairstyle"
                        c1 = c1 or "anarkali suit"
                        c2 = c2 or "silk saree"
                        c3 = c3 or "straight kurta"
                        c4 = c4 or "floral dress"
                        c5 = c5 or "pantsuit women"

                        images = {
                            "yoga": fetch_image_from_internet(yoga_q),
                            "hair": fetch_image_from_internet(hair_q),
                            "c1": fetch_image_from_internet(c1),
                            "c2": fetch_image_from_internet(c2),
                            "c3": fetch_image_from_internet(c3),
                            "c4": fetch_image_from_internet(c4),
                            "c5": fetch_image_from_internet(c5),
                            "yoga_q": yoga_q,
                            "hair_q": hair_q,
                        }

                        pdf_bytes = build_pdf_and_return_bytes(name or "Customer", ai_text, images)

                        st.balloons()
                        st.success("🎉 High-aesthetic visual e-book successfully compiled using live internet assets!")
                        st.download_button(label="📥 Download Custom E-Book Portfolio (PDF)", data=pdf_bytes, file_name=f"Ananya_Visual_Portfolio_{name or 'customer'}.pdf", mime="application/pdf")

                    except Exception as e:
                        st.error(f"Processing structural layout error: {e}")
