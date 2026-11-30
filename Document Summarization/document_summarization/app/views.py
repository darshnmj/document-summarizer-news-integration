from django.shortcuts import render,redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login,logout
from .models import *
import PyPDF2



import nltk

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')
    
    
# Create your views here.
def index(request):
    return render(request, 'index.html')

def register(request):
    if request.method == "POST":
        fname = request.POST.get('fname')
        lname = request.POST.get('lname')
        username = request.POST.get('username')   # email as username
        password = request.POST.get('password')
        cpassword = request.POST.get('cpassword')

        if password != cpassword:
            messages.error(request, "Passwords do not match!")
            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "User already exists!")
            return redirect("register")

        # Create Django User
        user = User.objects.create_user(username=username, password=password,
                                        first_name=fname, last_name=lname, email=username)


        messages.success(request, "Registration Successfully.")
        return redirect("log_in")

    return render(request, "register.html")

def log_in(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, "Logged in successfully.")
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid credentials. Please try again.")
            return redirect("log_in")

    return render(request, "log_in.html")



from django.shortcuts import render,redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login,logout
from .models import *
import PyPDF2
import re
import requests
from .models import UploadedPDF

# -----------------------
# 🔥 GNews API KEY
# -----------------------
GNEWS_API_KEY = "ae5c0aed0b3b6f2f548855f0f55c5d29"


# -----------------------------------------------------
# ✔ 1) Clean text function (EXTRA IMPORTANT)
# -----------------------------------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


# -----------------------------------------------------
# ✔ 2) Simple Keyword Extractor (NO LIBRARY REQUIRED)
# -----------------------------------------------------
def extract_keywords(text):
    common_words = ["the", "and", "for", "that", "with", "this", "from", "was",
                    "are", "have", "has", "will", "would", "there", "their"]

    words = text.split(" ")
    freq = {}

    for w in words:
        if len(w) > 4 and w not in common_words:
            freq[w] = freq.get(w, 0) + 1

    # Top 3 keywords
    keywords = sorted(freq, key=freq.get, reverse=True)[:3]

    if not keywords:
        return ["news"]

    return keywords


# -----------------------------------------------------
# ✔ 3) GNews API Fetch
# -----------------------------------------------------
def get_related_news(query):
    try:
        url = f"https://gnews.io/api/v4/search?q={query}&lang=en&max=10&apikey={GNEWS_API_KEY}"
        response = requests.get(url).json()
        return response.get("articles", [])
    except:
        return []

from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer


def summarize_text(text):
    parser = PlaintextParser.from_string(text, Tokenizer("english"))
    summarizer = LsaSummarizer()
    
    # Number of points you want in summary
    summary = summarizer(parser.document, 5)

    # Create vertical bullet points
    result = ""
    for sentence in summary:
        result += f"• {sentence}\n\n"   # ⚡ Two \n for spacing
    
    return result


# -----------------------------------------------------
# ✔ MAIN DASHBOARD
# -----------------------------------------------------
def dashboard(request):
    uploaded_file_name = None
    extracted_text = None
    translated_text = None
    selected_lang = 'en'
    related_news = []
    active_section = "dashboard"

    # ---------------- PDF Upload ----------------
    if request.method == "POST" and request.FILES.get("pdf_file"):
        pdf = request.FILES["pdf_file"]
        uploaded_file_name = pdf.name
        
        UploadedPDF.objects.create(
            user=request.user,
            file_name=uploaded_file_name
        )

        # 🔥 STORE OBJECT (IMPORTANT FIX)
        history_obj = DocumentHistory.objects.create(
            user=request.user,
            file_name=uploaded_file_name,
            language="English",
            status="Uploaded"
        )

        # Save file temporarily
        with open("temp.pdf", "wb+") as destination:
            for chunk in pdf.chunks():
                destination.write(chunk)

        active_section = "profile"

        return render(request, "dashboard.html", {
            "uploaded_file_name": uploaded_file_name,
            "extracted_text": None,
            "translated_text": None,
            "selected_lang": 'en',
            "related_news": [],
            "active_section": active_section,
            # 🔥 ONLY CURRENT USER DATA
            "history": DocumentHistory.objects.filter(user=request.user).order_by('-created_at')
        })

    # ---------------- Extract Text + Translation ----------------
    if request.method == "POST" and request.POST.get("extract"):
        try:
            with open("temp.pdf", "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

            full_text = text.strip()

            # Generate Summary
            summary = summarize_text(full_text)

            # ====================== TRANSLATION LOGIC ======================
            selected_lang = request.POST.get('target_language', 'en')

            if selected_lang == 'en' or not full_text:
                translated_text = summary
            else:
                try:
                    max_chunk = 4500
                    chunks = [full_text[i:i+max_chunk] for i in range(0, len(full_text), max_chunk)]
                    
                    translated_chunks = []
                    translator = GoogleTranslator(source='auto', target=selected_lang)
                    
                    for chunk in chunks:
                        if chunk.strip():
                            translated = translator.translate(chunk)
                            translated_chunks.append(translated)
                    
                    translated_text = "".join(translated_chunks)
                    
                except Exception as trans_error:
                    translated_text = f"Translation failed: {str(trans_error)}\n\nOriginal Summary:\n{summary[:1000]}..."
            # =============================================================

            # 🔥 CORRECT HISTORY UPDATE (LATEST RECORD ONLY)
            lang_map = {
                "en": "English",
                "mr": "Marathi",
                "hi": "Hindi"
            }

            history_obj = DocumentHistory.objects.filter(user=request.user).order_by('-created_at').first()

            if history_obj:
                history_obj.language = lang_map.get(selected_lang, "English")
                history_obj.status = "Completed"
                history_obj.extracted_text = translated_text if selected_lang != 'en' else summary
                history_obj.save()

            # Clean text for news
            cleaned = clean_text(full_text)
            keywords = extract_keywords(cleaned)
            final_query = " ".join(keywords)

            related_news = get_related_news(final_query)

            active_section = "settings"

            return render(request, "dashboard.html", {
                "uploaded_file_name": "temp.pdf",
                "extracted_text": summary,
                "translated_text": translated_text,
                "selected_lang": selected_lang,
                "related_news": related_news,
                "active_section": active_section,
                "keywords": keywords,
                # 🔥 ONLY CURRENT USER DATA
                "history": DocumentHistory.objects.filter(user=request.user).order_by('-created_at')
            })

        except Exception as e:
            print("Error:", e)
            messages.error(request, "Error while processing PDF!")
            active_section = "profile"

    # Default render
    return render(request, "dashboard.html", {
        "active_section": active_section,
        "selected_lang": selected_lang,
        # 🔥 ONLY CURRENT USER DATA
        "history": DocumentHistory.objects.filter(user=request.user).order_by('-created_at')
    })

def text(request):
    return render(request, "text.html")


def log_out(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("/")



from django.shortcuts import render
# ... tumchya existing imports

# Nava import (googletrans remove kara)
from deep_translator import GoogleTranslator


def your_upload_and_extract_view(request):   
    
    extracted_text = None
    uploaded_file_name = None
    translated_text = None
    selected_lang = 'en'   # default English

    if request.method == 'POST':
        
        if 'pdf_file' in request.FILES:
            # ... tumcha existing upload + save logic
            uploaded_file_name = request.FILES['pdf_file'].name

        elif 'extract' in request.POST:
            # ... tumcha existing PDF text extraction logic
            extracted_text = "Tumchya PDF madhun kadhla gela text yeth..."   # ← yeth tumcha real extracted_text variable

            # ====================== NAVA TRANSLATION CODE ======================
            selected_lang = request.POST.get('target_language', 'en')

            try:
                if selected_lang == 'en':
                    translated_text = extracted_text   # English sathi translate nako karu
                else:
                    translator = GoogleTranslator(source='auto', target=selected_lang)
                    translated_text = translator.translate(extracted_text)
            except Exception as e:
                translated_text = f"Translation error: {str(e)}\n\n--- Original Text ---\n{extracted_text[:1500]}..."
            # =====================================================================

    context = {
        'uploaded_file_name': uploaded_file_name,
        'extracted_text': extracted_text,      # original text (optional)
        'translated_text': translated_text,    # ← he display karayche
        'selected_lang': selected_lang,
    }

    return render(request, 'your_template.html', context)





# def your_view(request):
#     uploaded_file_name = None
#     extracted_text = None

#     if request.method == "POST":

#         # 📂 Upload + Extract SAME TIME (important)
#         if request.FILES.get("pdf_file"):
#             pdf_file = request.FILES["pdf_file"]
#             uploaded_file_name = pdf_file.name

#             import io
#             pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_file.read()))

#             text = ""
#             for page in pdf_reader.pages:
#                 text += page.extract_text() or ""

#             extracted_text = text

#             # ✅ DATABASE SAVE
#             DocumentHistory.objects.create(
#                 file_name=uploaded_file_name,
#                 extracted_text=extracted_text
#             )

#     return render(request, "your_template.html", {
#         "uploaded_file_name": uploaded_file_name,
#         "extracted_text": extracted_text
#     })