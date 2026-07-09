import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_file
import io
from gtts import gTTS
from flask_cors import CORS
from textblob import TextBlob
from openai import OpenAI
from deep_translator import GoogleTranslator
from models import db, ChatHistory, EmergencyContact
import requests
import math
try:
    from transformers import pipeline
    HF_AVAILABLE = True
except Exception:
    HF_AVAILABLE = False
    pipeline = None
from functools import lru_cache
import threading
from concurrent.futures import ThreadPoolExecutor
import json

load_dotenv()

# Groq uses OpenAI-compatible SDK — just point to Groq's base URL
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

GROQ_MODEL = "llama-3.1-8b-instant"  # Fast, free, multilingual

# Initialize thread pool for parallel processing
executor = ThreadPoolExecutor(max_workers=3)

# Initialize Hugging Face sentiment pipeline - LAZY LOADED
sentiment_pipeline = None

def get_sentiment_pipeline():
    """Lazy load sentiment pipeline on first use"""
    global sentiment_pipeline
    if not HF_AVAILABLE:
        return None
    if sentiment_pipeline is None:
        try:
            print("Loading Hugging Face sentiment model (first use only)...")
            sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model="nlptown/bert-base-multilingual-uncased-sentiment",
                device=-1
            )
            print("Sentiment model loaded successfully")
        except Exception as e:
            print(f"Warning: Could not load Hugging Face sentiment model: {e}")
            sentiment_pipeline = False
    return sentiment_pipeline if sentiment_pipeline else None

@lru_cache(maxsize=1024)
def translate_cached(text: str, target: str):
    try:
        return GoogleTranslator(source="auto", target=target).translate(text)
    except Exception as e:
        print(f"Translation error: {e}")
        return text

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatbot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    db.create_all()

SENSITIVE_KEYWORDS = {
    "en": ["die", "suicide", "kill myself", "kill me", "end my life", "no more", "can't live", "want to die", "going to die", "i will die"],
    "hi": ["मरना", "आत्महत्या", "मर जाऊंगा", "खुद को मारूंगा", "जीना नहीं", "मृत्यु", "मर जाऊं", "जान देना"],
    "bn": ["মরা", "আত্মহত্যা", "মেরে ফেলব", "নিজেকে মারব", "জীবন শেষ", "মৃত্যু", "মরতে চাই"],
    "te": ["చంపు", "ఆత్మహత్య", "చనిపోతాను", "నన్ను చంపుకో", "జీవితం చేసుకోను", "సంపూర్ణ", "చలించటానికి"],
    "ta": ["சாகு", "தற்கொலை", "வாழ", "விடுமாறு", "சாவு", "மரணம்", "சாய்ந்து விட"],
    "kn": ["ಸಾಯಿ", "ಆತ್ಮಹತ್ಯೆ", "ಸಾಯುತ್ತೆನೆ", "ಬದುಕಲಾರದೆ", "ಜೀವನ ಮುಗಿಸುತ್ತೆನೆ"],
    "ml": ["മരിക്കും", "ആത്മഹത്യ", "ജീവൻ മുടക്കും", "ജീവിക്കാനാവില്ല", "മരണം"],
    "mr": ["मरणे", "आत्मघात", "जीवन संपवून", "मार", "मरुन याऊ"],
    "gu": ["મરુ", "આત્મહત્યા", "જીવન સમાપ્ત", "મૃત્યુ"],
    "or": ["ମୃତ୍ୟୁ", "ଆତ୍ମହତ୍ୟା", "ମରିବି", "ଜୀବନ ଶେଷ", "ଚାଲିଯିବି"],
}

def detect_sensitive_keywords(text):
    text_lower = text.lower()
    for lang_keywords in SENSITIVE_KEYWORDS.values():
        for keyword in lang_keywords:
            if keyword.lower() in text_lower:
                return True
    return False

def analyze_severity_with_ai(user_text, translated_en):
    """Use Groq/LLaMA to analyze severity of mental health crisis statements"""
    try:
        severity_prompt = f"""You are a mental health crisis assessment AI. Analyze the following statement from a farmer and determine the severity level.

User statement: "{user_text}"
(English translation: "{translated_en}")

Respond with ONLY a JSON object (no other text, no markdown, no backticks):
{{
    "severity": "low",
    "is_suicidal": false,
    "is_self_harm": false,
    "reasoning": "brief reason"
}}

severity must be one of: critical, high, moderate, low
- critical: Explicit suicidal intent, self-harm threats, immediate danger
- high: Strong expressions of hopelessness, wanting to die, despair
- moderate: Distress but not immediate danger
- low: General sadness or complaints

If the statement expresses suicidal/self-harm intent in ANY language, mark as critical."""

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a mental health crisis assessment expert. Respond ONLY with valid JSON, no markdown, no backticks, no extra text."},
                {"role": "user", "content": severity_prompt}
            ],
            temperature=0.3,
            max_tokens=150,
        )

        response_text = response.choices[0].message.content.strip()

        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
                return result
        except:
            pass

        return {"severity": "moderate", "is_suicidal": False, "is_self_harm": False, "reasoning": "Analysis failed"}
    except Exception as e:
        print(f"AI severity analysis error: {e}")
        return {"severity": "low", "is_suicidal": False, "is_self_harm": False, "reasoning": "Analysis unavailable"}

def analyze_emotion_fast(text):
    """Fast keyword-based emotion detection."""
    text_lower = text.lower()
    emotion_keywords = {
        "hopeful": ["hope", "better", "improve", "good", "happy", "smile", "खुश", "अच्छा", "बेहतर"],
        "anxious": ["worry", "anxious", "stress", "concern", "fear", "scared", "चिंता", "डर"],
        "sad": ["sad", "depressed", "unhappy", "down", "lonely", "hopeless", "उदास", "दुःख"],
        "frustrated": ["angry", "frustrated", "fed up", "annoyed", "irritated", "गुस्से", "नाराज"],
        "confused": ["confused", "lost", "unclear", "unsure", "don't know", "what to do", "भ्रमित"],
    }
    scores = {}
    for emotion, keywords in emotion_keywords.items():
        scores[emotion] = sum(1 for kw in keywords if kw.lower() in text_lower)
    if max(scores.values()) > 0:
        return max(scores, key=scores.get)
    return "neutral"

def analyze_emotion_with_ai(user_text, translated_en):
    """Use Groq/LLaMA to analyze emotional state."""
    try:
        fast_emotion = analyze_emotion_fast(user_text)
        if fast_emotion != "neutral":
            return fast_emotion

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "Respond with ONE emotion word only, lowercase. Valid options: hopeful, anxious, sad, frustrated, confused, neutral, distressed"},
                {"role": "user", "content": f'Classify emotion: "{user_text[:80]}"'}
            ],
            temperature=0.3,
            max_tokens=10,
        )

        emotion = response.choices[0].message.content.strip().lower()
        valid_emotions = ["hopeful", "anxious", "sad", "frustrated", "confused", "neutral", "distressed"]
        if emotion in valid_emotions:
            return emotion
        elif any(w in emotion for w in ["hope", "positive", "good", "better"]):
            return "hopeful"
        elif any(w in emotion for w in ["angry", "frustrat"]):
            return "frustrated"
        elif any(w in emotion for w in ["worry", "anxious", "stress"]):
            return "anxious"
        elif any(w in emotion for w in ["sad", "depressed", "hopeless"]):
            return "sad"
        elif any(w in emotion for w in ["confus", "lost", "unclear"]):
            return "confused"
        return "neutral"
    except Exception as e:
        print(f"Emotion analysis error: {e}")
        return "neutral"

def analyze_sentiment_huggingface(text):
    """Hugging Face multilingual sentiment. Returns (polarity, label)."""
    pipe = get_sentiment_pipeline()
    if not pipe:
        return None, None
    try:
        text = text[:512] if len(text) > 512 else text
        result = pipe(text)[0]
        label = result['label'].lower()
        label_map = {'1 star': -1.0, '2 stars': -0.5, '3 stars': 0.0, '4 stars': 0.5, '5 stars': 1.0}
        return label_map.get(label, 0.0), label
    except Exception as e:
        print(f"Hugging Face sentiment error: {e}")
        return None, None

def generate_ai_reply(user_text, translated_en, lang, emotion=None):
    """Generate a short empathetic reply using Groq/LLaMA."""
    language_names = {
        'en': 'English', 'hi': 'Hindi', 'te': 'Telugu', 'ta': 'Tamil',
        'kn': 'Kannada', 'ml': 'Malayalam', 'mr': 'Marathi', 'bn': 'Bengali',
        'gu': 'Gujarati', 'pa': 'Punjabi', 'or': 'Odia'
    }
    target_lang_name = language_names.get(lang, lang)
    system_prompt = (
        "You are a supportive farming assistant. "
        "Respond ONLY in the target language in 1-2 sentences. "
        "Be kind, simple, and empathetic."
    )
    user_message = (
        f"Language: {target_lang_name}. "
        f"Message: {user_text[:100]}\n"
        f"Reply in {target_lang_name} only (1-2 sentences, simple words):"
    )
    if emotion:
        user_message += f" ({emotion} tone)"

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        temperature=0.7,
        max_tokens=120,
    )
    return response.choices[0].message.content.strip()

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_text = data.get("text", "")
    lang = data.get("lang", "en")

    if not user_text:
        return jsonify({"reply": "I am listening."})

    translated_en = translate_cached(user_text, "en")
    concerning_keywords = ["die", "suicide", "kill", "help", "emergency", "danger", "मर", "आत्मह"]
    is_potentially_critical = any(keyword.lower() in user_text.lower() for keyword in concerning_keywords)

    emotion = "neutral"
    polarity = 0
    severity_analysis = {"severity": "low", "is_suicidal": False, "is_self_harm": False}

    try:
        futures = {}
        futures['emotion'] = executor.submit(analyze_emotion_with_ai, user_text, translated_en)
        futures['sentiment'] = executor.submit(analyze_sentiment_huggingface, translated_en)
        if is_potentially_critical:
            futures['severity'] = executor.submit(analyze_severity_with_ai, user_text, translated_en)

        try:
            emotion = futures['emotion'].result(timeout=5) or "neutral"
        except:
            emotion = "neutral"

        try:
            result = futures['sentiment'].result(timeout=5)
            polarity = result[0] if result and result[0] is not None else TextBlob(translated_en).sentiment.polarity
        except:
            polarity = TextBlob(translated_en).sentiment.polarity

        if 'severity' in futures:
            try:
                severity_analysis = futures['severity'].result(timeout=6)
            except:
                pass

    except Exception as e:
        print(f"Parallel execution error: {e}")
        emotion = "neutral"
        polarity = TextBlob(translated_en).sentiment.polarity

    is_critical = severity_analysis.get("is_suicidal") or severity_analysis.get("is_self_harm")
    severity_level = severity_analysis.get("severity", "low")

    if severity_level == "critical":
        emotion, polarity = "distressed", -0.95
    elif severity_level == "high":
        emotion, polarity = "distressed", -0.80
    elif is_critical:
        emotion, polarity = "distressed", -0.85
    elif polarity < -0.5:
        emotion = "sad"
    elif polarity > 0.5:
        emotion = "hopeful"

    try:
        ai_reply = generate_ai_reply(user_text, translated_en, lang, emotion)
    except Exception as e:
        print(f"Reply generation error: {e}")
        return jsonify({"error": "Could not generate reply. Please try again."}), 503

    is_emergency = is_critical or severity_level in ["critical", "high"] or any(
        kw in user_text.lower() for kw in ["help", "emergency", "urgent", "danger"]
    )

    helpline_local = ""
    if is_critical or severity_level in ["critical", "high"]:
        helpline_en = "You are not alone. Please call 1800-599-0019 to talk to someone."
        try:
            helpline_local = "\n\n" + translate_cached(helpline_en, lang)
        except:
            helpline_local = "\n\n" + helpline_en

    final_reply = ai_reply + helpline_local

    def save_to_db():
        try:
            with app.app_context():
                chat_record = ChatHistory(
                    user_message=user_text,
                    bot_reply=final_reply,
                    language=lang,
                    sentiment_score=polarity,
                    emotion=emotion,
                    is_emergency=is_emergency or is_critical or severity_level in ["critical", "high"],
                )
                db.session.add(chat_record)
                db.session.commit()
        except Exception as e:
            print(f"DB error: {e}")

    threading.Thread(target=save_to_db, daemon=True).start()

    return jsonify({
        "reply": final_reply,
        "sentiment_score": polarity,
        "emotion": emotion,
        "is_emergency": is_emergency or is_critical or severity_level in ["critical", "high"],
        "is_critical": is_critical or severity_level in ["critical", "high"],
        "severity_level": severity_level,
    })


@app.route("/tts", methods=["POST"])
def tts():
    data = request.json or {}
    text = data.get("text", "")
    lang = data.get("lang", "en")
    if not text:
        return jsonify({"error": "no text provided"}), 400
    primary = str(lang).split("-")[0]
    try:
        try:
            tts_obj = gTTS(text=text, lang=primary)
            buf = io.BytesIO()
            tts_obj.write_to_fp(buf)
            buf.seek(0)
            return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
        except Exception:
            for fallback in ("hi", "en"):
                if fallback == primary:
                    continue
                try:
                    tts_obj = gTTS(text=text, lang=fallback)
                    buf = io.BytesIO()
                    tts_obj.write_to_fp(buf)
                    buf.seek(0)
                    return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
                except Exception:
                    continue
            raise
    except Exception as e:
        return jsonify({"error": "tts_failed", "details": str(e)}), 500


@app.route("/chat-history", methods=["GET"])
def chat_history():
    try:
        limit = request.args.get("limit", 50, type=int)
        records = ChatHistory.query.order_by(ChatHistory.timestamp.desc()).limit(limit).all()
        return jsonify([r.to_dict() for r in reversed(records)])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/emergency-helplines", methods=["GET"])
def emergency_helplines():
    try:
        lang = request.args.get("lang", "en")
        lat = request.args.get("lat", type=float)
        lon = request.args.get("lon", type=float)

        helplines = EmergencyContact.query.filter_by(language=lang).all()
        if helplines:
            helplines_data = [h.to_dict() for h in helplines]
        else:
            helplines_data = [
                {"id": 1, "country": "India", "helpline_name": "AASRA Mental Health Support", "helpline_number": "9820466726", "helpline_url": "https://www.aasra.info", "language": lang},
                {"id": 2, "country": "India", "helpline_name": "iCALL Helpline", "helpline_number": "9152987821", "helpline_url": "https://icallhelpline.org", "language": lang},
                {"id": 3, "country": "India", "helpline_name": "Vandrevala Foundation", "helpline_number": "9999666555", "helpline_url": "https://vandrevalafoundation.com", "language": lang},
            ]

        state_name = None
        nearest_police = None
        if lat and lon:
            try:
                r = requests.get("https://nominatim.openstreetmap.org/reverse", params={"format": "jsonv2", "lat": lat, "lon": lon}, timeout=5)
                if r.status_code == 200:
                    address = r.json().get("address", {})
                    state_name = address.get("state") or address.get("region") or address.get("county")
            except:
                pass

            try:
                import re
                bbox_delta = 0.05
                bbox = f"{lat-bbox_delta},{lon-bbox_delta},{lat+bbox_delta},{lon+bbox_delta}"
                resp = requests.get("https://overpass-api.de/api/interpreter", params={"data": f"[bbox:{bbox}];(node[amenity=police];way[amenity=police];relation[amenity=police];);out center;"}, timeout=6)
                candidates = []
                if resp.status_code == 200:
                    for line in resp.text.split('\n'):
                        if 'lat=' in line and 'lon=' in line:
                            try:
                                lm = re.search(r'lat="([\d.-]+)"', line)
                                lonm = re.search(r'lon="([\d.-]+)"', line)
                                if lm and lonm:
                                    plat, plon = float(lm.group(1)), float(lonm.group(1))
                                    candidates.append({"lat": plat, "lon": plon, "distance_km": haversine(lat, lon, plat, plon)})
                            except:
                                pass
                if candidates:
                    nearest = sorted(candidates, key=lambda x: x['distance_km'])[0]
                    nearest_police = {"name": "Police Station", "lat": nearest['lat'], "lon": nearest['lon'], "distance_km": nearest['distance_km']}
            except:
                pass

        try:
            for h in helplines_data:
                if lang and lang != 'en':
                    try:
                        h['helpline_name'] = GoogleTranslator(source='auto', target=lang).translate(h.get('helpline_name', ''))
                    except:
                        pass
        except:
            pass

        return jsonify({"state": state_name, "helplines": helplines_data, "nearest_police": nearest_police})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/init-helplines", methods=["POST"])
def init_helplines():
    try:
        EmergencyContact.query.delete()
        helplines = [
            EmergencyContact(country="India", helpline_name="AASRA Mental Health Support", helpline_number="9820466726", helpline_url="https://www.aasra.info", language="en"),
            EmergencyContact(country="India", helpline_name="iCall Helpline", helpline_number="9152987821", helpline_url="https://www.icallhelpline.org", language="en"),
            EmergencyContact(country="India", helpline_name="Vandrevala Foundation", helpline_number="9999 666 555", helpline_url="https://www.vandrevalafoundation.com", language="en"),
        ]
        for h in helplines:
            db.session.add(h)
        db.session.commit()
        return jsonify({"status": "helplines initialized"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@app.route("/nearby-services", methods=["POST"])
def nearby_services():
    try:
        data = request.json or {}
        lat = data.get("lat")
        lon = data.get("lon")
        service_type = data.get("service_type", "hospital")
        radius = data.get("radius", 5)

        if not lat or not lon:
            return jsonify({"error": "latitude and longitude required"}), 400

        overpass_queries = {
            "hospital": "[amenity=hospital]", "health_center": "[amenity=clinic|amenity=doctors]",
            "police": "[amenity=police]", "fire": "[amenity=fire_station]", "ambulance": "[amenity=ambulance_station]",
        }
        query_tag = overpass_queries.get(service_type, overpass_queries["hospital"])
        nearby = []

        try:
            import re
            bbox_delta = radius / 111.0
            bbox = f"{lat-bbox_delta},{lon-bbox_delta},{lat+bbox_delta},{lon+bbox_delta}"
            response = requests.get("https://overpass-api.de/api/interpreter", params={"data": f"[bbox:{bbox}];({query_tag};);out center;"}, timeout=5)
            if response.status_code == 200:
                for line in response.text.split('\n'):
                    if '<node' in line and 'lat=' in line and 'lon=' in line:
                        try:
                            lm = re.search(r'lat="([\d.-]+)"', line)
                            lonm = re.search(r'lon="([\d.-]+)"', line)
                            if lm and lonm:
                                nearby.append({"name": service_type.replace('_', ' ').title(), "lat": float(lm.group(1)), "lon": float(lonm.group(1)), "distance_km": haversine(lat, lon, float(lm.group(1)), float(lonm.group(1)))})
                        except:
                            pass
        except:
            pass

        if not nearby:
            facility_map = {
                "hospital": [{"name": "Apollo Hospitals", "address": "Central Medical District", "phone": "104"}, {"name": "Max Health Care", "address": "City Healthcare Center", "phone": "108"}, {"name": "Fortis Healthcare", "address": "Emergency Response Unit", "phone": "102"}],
                "health_center": [{"name": "Primary Health Center", "address": "Community Health", "phone": "108"}, {"name": "Rural Medical Center", "address": "Village Healthcare", "phone": "108"}],
                "police": [{"name": "Police Control Room", "address": "City Police Station", "phone": "100"}, {"name": "Women's Police Cell", "address": "Women Safety Center", "phone": "1091"}],
                "fire": [{"name": "Fire & Rescue Station", "address": "Emergency Response", "phone": "101"}],
            }
            for i, fac in enumerate(facility_map.get(service_type, facility_map["hospital"])[:5]):
                nearby.append({"name": fac["name"], "address": fac["address"], "lat": lat + (0.01 * (i - 2)), "lon": lon + (0.01 * (i - 2)), "distance_km": 1.2 + (i * 0.8), "phone": fac["phone"]})

        return jsonify({"service_type": service_type, "user_location": {"lat": lat, "lon": lon}, "nearby": sorted(nearby, key=lambda x: x["distance_km"])[:5]}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        data = request.json or {}
        text = data.get("text", "")
        if not text:
            return jsonify({"error": "no text provided"}), 400
        translated_en = GoogleTranslator(source="auto", target="en").translate(text)
        return jsonify(analyze_severity_with_ai(text, translated_en)), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/translate", methods=["POST"])
def translate():
    try:
        data = request.json or {}
        text = data.get("text", "")
        target = data.get("target", "en")
        if not text:
            return jsonify({"error": "no text provided"}), 400
        translated = GoogleTranslator(source="auto", target=target).translate(text)
        return jsonify({"translated": translated}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/speech-to-text", methods=["POST"])
def speech_to_text():
    try:
        from google_speech_handler import transcribe_audio
        if 'file' not in request.files:
            return jsonify({"error": "No audio file provided"}), 400
        audio_file = request.files['file']
        language = request.form.get('language', 'en')
        if not audio_file or audio_file.filename == '':
            return jsonify({"error": "Empty audio file"}), 400
        result = transcribe_audio(audio_file.read(), language)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e), "transcript": ""}), 500


@app.route("/sentiment-history", methods=["GET"])
def sentiment_history():
    try:
        limit = request.args.get("limit", 50, type=int)
        emotion = request.args.get("emotion", None)
        language = request.args.get("language", None)
        query = ChatHistory.query.order_by(ChatHistory.timestamp.desc()).limit(limit)
        if emotion:
            query = query.filter_by(emotion=emotion)
        if language:
            query = query.filter_by(language=language)
        records = query.all()
        sentiment_stats = {"total_messages": len(records), "average_sentiment": 0, "emotion_breakdown": {}, "messages": []}
        if records:
            sentiment_stats["average_sentiment"] = round(sum(r.sentiment_score or 0 for r in records) / len(records), 2)
            from collections import Counter
            sentiment_stats["emotion_breakdown"] = dict(Counter(r.emotion for r in records if r.emotion))
            sentiment_stats["messages"] = [{"user_message": r.user_message[:100], "sentiment_score": r.sentiment_score, "emotion": r.emotion, "is_emergency": r.is_emergency, "timestamp": r.timestamp.isoformat() if r.timestamp else None} for r in records[:10]]
        return jsonify(sentiment_stats), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


if __name__ == "__main__":
    app.run(debug=True, port=5002)