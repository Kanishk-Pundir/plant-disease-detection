import os
import sys
import io
import json
import math
import threading
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from dotenv import load_dotenv

# Add backend directory to sys.path so we can import local modules
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

load_dotenv()

# ============================================================
# CNN / Disease Detection imports
# ============================================================
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.efficientnet import preprocess_input as efficientnet_preprocess
import numpy as np
from PIL import Image

# ============================================================
# Farmer Chat imports
# ============================================================
from gtts import gTTS
from textblob import TextBlob
from openai import OpenAI
from deep_translator import GoogleTranslator
from models import db, ChatHistory, EmergencyContact
import requests

try:
    from transformers import pipeline as hf_pipeline
    HF_AVAILABLE = True
except Exception:
    HF_AVAILABLE = False
    hf_pipeline = None

# ============================================================
# Govt Schemes imports
# ============================================================
from govt_engine import match_schemes, match_loans, validate_farmer_input, sanitize_input as sanitize_govt_input

# ============================================================
# Expert Recommendations imports
# ============================================================
from expert_services import (
    WeatherService, AdvisoryService, SMSService,
    SeasonalService, MarketService, CropRecommendationService
)

_expert_weather  = WeatherService()
_expert_advisory = AdvisoryService()
_expert_sms      = SMSService()
_expert_seasonal = SeasonalService()
_expert_market   = MarketService()
_expert_crop_rec = CropRecommendationService()

# ============================================================
# Flask App Setup
# ============================================================
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# SQLAlchemy config for chat history
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatbot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
with app.app_context():
    db.create_all()

print("="*60)
print("KrishiMitra Backend - Starting (Unified)...")
print("="*60)

# ============================================================
# CNN MODEL SETUP
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANT_DETECTOR_PATH = os.path.join(BASE_DIR, 'models', 'plant_detector_model.h5')
PLANT_CLASSES_PATH = os.path.join(BASE_DIR, 'models', 'plant_detector_classes.json')
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'crop_disease_efficientnet.keras')
CLASS_INDICES_PATH = os.path.join(BASE_DIR, 'models', 'class_indices.json')

print(f"\nProject root: {BASE_DIR}")

for path, name in [
    (MODEL_PATH, 'Disease model'),
    (CLASS_INDICES_PATH, 'Class indices'),
    (PLANT_DETECTOR_PATH, 'Plant detector model'),
    (PLANT_CLASSES_PATH, 'Plant detector classes')
]:
    if not os.path.exists(path):
        print(f"\n[ERROR]: {name} not found at {path}")
        exit(1)

print("\n[OK] All required files found")

def preprocess_for_plant_detector(image_bytes):
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode != 'RGB':
        img = img.convert('RGB')
    img = img.resize((224, 224))
    img_array = np.array(img, dtype=np.float32) / 255.0
    return np.expand_dims(img_array, axis=0)

def preprocess_for_disease_classifier(image_bytes):
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode != 'RGB':
        img = img.convert('RGB')
    img = img.resize((224, 224))
    img_array = np.array(img, dtype=np.float32)
    img_array = efficientnet_preprocess(img_array)
    return np.expand_dims(img_array, axis=0)

print("\nLoading plant detector model...")
try:
    plant_detector = load_model(PLANT_DETECTOR_PATH)
    print("[OK] Plant detector loaded!")
except Exception as e:
    print(f"[ERROR] Error loading plant detector: {e}")
    exit(1)

with open(PLANT_CLASSES_PATH, 'r') as f:
    plant_class_indices = json.load(f)
plant_idx = plant_class_indices.get('plant', 1)
print(f"[OK] Plant class index: {plant_idx}")

print("\nLoading disease classifier model...")
try:
    model = load_model(MODEL_PATH)
    print("[OK] Disease model loaded!")
except Exception as e:
    print(f"[ERROR] Error loading disease model: {e}")
    exit(1)

with open(CLASS_INDICES_PATH, 'r') as f:
    class_indices = json.load(f)
idx_to_class = {v: k for k, v in class_indices.items()}
print(f"[OK] Loaded {len(class_indices)} classes")

DISEASE_INFO_PATH = os.path.join(BASE_DIR, 'backend', 'disease_info.json')
if os.path.exists(DISEASE_INFO_PATH):
    with open(DISEASE_INFO_PATH, 'r', encoding='utf-8') as f:
        disease_info = json.load(f)
    print(f"[OK] Loaded info for {len(disease_info)} diseases")
else:
    disease_info = {}

def is_plant_image(image_bytes, threshold=0.6):
    processed = preprocess_for_plant_detector(image_bytes)
    prediction = plant_detector.predict(processed, verbose=0)
    plant_probability = float(prediction[0][0])
    if plant_idx == 0:
        plant_probability = 1 - plant_probability
    return plant_probability >= threshold, plant_probability

# ============================================================
# FARMER CHAT SETUP
# ============================================================
chat_client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
GROQ_MODEL = "llama-3.1-8b-instant"
executor = ThreadPoolExecutor(max_workers=3)
sentiment_pipeline_obj = None

def get_sentiment_pipeline():
    global sentiment_pipeline_obj
    if not HF_AVAILABLE:
        return None
    if sentiment_pipeline_obj is None:
        try:
            sentiment_pipeline_obj = hf_pipeline(
                "sentiment-analysis",
                model="nlptown/bert-base-multilingual-uncased-sentiment",
                device=-1
            )
        except Exception as e:
            print(f"Warning: Could not load HF sentiment model: {e}")
            sentiment_pipeline_obj = False
    return sentiment_pipeline_obj if sentiment_pipeline_obj else None

@lru_cache(maxsize=1024)
def translate_cached(text: str, target: str):
    try:
        return GoogleTranslator(source="auto", target=target).translate(text)
    except Exception as e:
        print(f"Translation error: {e}")
        return text

SENSITIVE_KEYWORDS = {
    "en": ["die", "suicide", "kill myself", "kill me", "end my life", "no more", "can't live", "want to die"],
    "hi": ["मरना", "आत्महत्या", "मर जाऊंगा"],
}

def detect_sensitive_keywords(text):
    text_lower = text.lower()
    for lang_keywords in SENSITIVE_KEYWORDS.values():
        for kw in lang_keywords:
            if kw.lower() in text_lower:
                return True
    return False

def analyze_severity_with_ai(user_text, translated_en):
    try:
        prompt = f"""Analyze severity of this farmer's statement: \"{user_text}\"
(English: \"{translated_en}\")
Respond ONLY with JSON:
{{"severity": "low", "is_suicidal": false, "is_self_harm": false, "reasoning": "brief"}}
severity: critical/high/moderate/low"""
        resp = chat_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a mental health crisis assessment expert. Respond ONLY with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3, max_tokens=150,
        )
        text = resp.choices[0].message.content.strip()
        start = text.find('{')
        end = text.rfind('}') + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception as e:
        print(f"AI severity error: {e}")
    return {"severity": "low", "is_suicidal": False, "is_self_harm": False, "reasoning": "Analysis unavailable"}

def analyze_emotion_fast(text):
    text_lower = text.lower()
    keywords = {
        "hopeful": ["hope", "better", "improve", "good", "happy"],
        "anxious": ["worry", "anxious", "stress", "fear"],
        "sad": ["sad", "depressed", "unhappy", "hopeless"],
        "frustrated": ["angry", "frustrated", "fed up"],
        "confused": ["confused", "lost", "unclear"],
    }
    scores = {e: sum(1 for kw in kws if kw in text_lower) for e, kws in keywords.items()}
    if max(scores.values()) > 0:
        return max(scores, key=scores.get)
    return "neutral"

def analyze_emotion_with_ai(user_text, translated_en):
    try:
        fast = analyze_emotion_fast(user_text)
        if fast != "neutral":
            return fast
        resp = chat_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "Respond with ONE emotion word only, lowercase. Options: hopeful, anxious, sad, frustrated, confused, neutral, distressed"},
                {"role": "user", "content": f'Classify emotion: "{user_text[:80]}"'}
            ],
            temperature=0.3, max_tokens=10,
        )
        emotion = resp.choices[0].message.content.strip().lower()
        valid = {"hopeful", "anxious", "sad", "frustrated", "confused", "neutral", "distressed"}
        return emotion if emotion in valid else "neutral"
    except Exception as e:
        print(f"Emotion analysis error: {e}")
        return "neutral"

def analyze_sentiment_huggingface(text):
    pipe = get_sentiment_pipeline()
    if not pipe:
        return None, None
    try:
        text = text[:512]
        result = pipe(text)[0]
        label_map = {'1 star': -1.0, '2 stars': -0.5, '3 stars': 0.0, '4 stars': 0.5, '5 stars': 1.0}
        return label_map.get(result['label'].lower(), 0.0), result['label']
    except Exception as e:
        print(f"HF sentiment error: {e}")
        return None, None

def generate_ai_reply(user_text, translated_en, lang, emotion=None):
    language_names = {
        'en': 'English', 'hi': 'Hindi', 'te': 'Telugu', 'ta': 'Tamil',
        'kn': 'Kannada', 'ml': 'Malayalam', 'mr': 'Marathi', 'bn': 'Bengali',
        'gu': 'Gujarati', 'pa': 'Punjabi', 'or': 'Odia'
    }
    target_lang = language_names.get(lang, lang)
    msg = f"Language: {target_lang}. Message: {user_text[:100]}\nReply in {target_lang} only (1-2 sentences):"
    if emotion:
        msg += f" ({emotion} tone)"
    resp = chat_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": "You are a supportive farming assistant. Respond ONLY in the target language in 1-2 sentences. Be kind, simple, and empathetic."},
            {"role": "user", "content": msg}
        ],
        temperature=0.7, max_tokens=120,
    )
    return resp.choices[0].message.content.strip()

# ============================================================
# ROUTES — Disease Detection
# ============================================================

@app.route('/')
def home():
    return jsonify({
        'message': 'KrishiMitra Unified API',
        'version': '2.0',
        'status': 'running',
        'endpoints': {
            'disease_detection': 'POST /predict',
            'chatbot': 'POST /chatbot/chat',
            'schemes': 'POST /api/recommend/schemes',
            'loans': 'POST /api/recommend/loans',
        }
    })

@app.route('/predict', methods=['POST'])
def predict_disease():
    try:
        language = request.form.get('language', 'en')
        supported_languages = ['en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'bn', 'gu']
        if language not in supported_languages:
            language = 'en'

        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400

        image_bytes = image_file.read()

        is_plant, plant_confidence = is_plant_image(image_bytes)

        if not is_plant:
            not_plant_messages = {
                'en': 'This does not appear to be a plant image. Please upload a clear photo of a plant leaf for disease detection.',
                'hi': 'यह पौधे की तस्वीर नहीं लगती है। कृपया रोग की पहचान के लिए पौधे की पत्ती की स्पष्ट तस्वीर अपलोड करें।',
                'kn': 'ಇದು ಸಸ್ಯದ ಚಿತ್ರವಾಗಿ ಕಾಣುತ್ತಿಲ್ಲ. ರೋಗ ಪತ್ತೆಗಾಗಿ ದಯವಿಟ್ಟು ಸಸ್ಯದ ಎಲೆಯ ಸ್ಪಷ್ಟ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
                'te': 'ఇది మొక్క చిత్రంగా కనిపించడం లేదు. ದಯಚೇಸಿ ವ್ಯಾಧಿ ಗುರುತಿಂಪು ಕೊಸಂ ಆಕು ಯೊಕ್ಕ ಸ್ಪಷ್ಟಮೈನ ಫೋಟೋನು ಅಪ್‌ಲೋಡ್ ಚೇಯಂಡಿ.',
                'ta': 'இது தாவர படமாக தெரியவில்லை. நோய் கண்டறிதலுக்கு தாவர இலையின் தெளிவான புகைப்படத்தை பதிவேற்றவும்.',
                'ml': 'ഇത് ഒരു സസ്യ ചിത്രമായി തോന്നുന്നില്ല. രോഗ നിർണ്ണയത്തിനായി ദയവായി ഒരു സസ്യ ഇലയുടെ വ്യക്തമായ ഫോട്ടോ അപ്‌ലോഡ് ചെയ്യുക.',
                'mr': 'हे वनस्पतीचे चित्र वाटत नाही. रोग ओळखण्यासाठी कृपया वनस्पतीच्या पानाचा स्पष्ट फोटो अपलोड करा.',
                'bn': 'এটি গাছের ছবি বলে মনে হচ্ছে না। রোগ সনাক্তকরণের জন্য দয়া করে একটি গাছের পাতার স্পষ্ট ছবি আপলোড করুন।',
                'gu': 'આ છોડની છબી લાગતી નથી. રોગ શોધ માટે કૃપા કરીને છોડના પાંદડાનો स्पष्ट फोटो अपलोड करो.'
            }
            return jsonify({
                'success': True, 'confident': False, 'not_plant': True,
                'message': not_plant_messages.get(language, not_plant_messages['en']),
                'plant_confidence': f'{plant_confidence*100:.2f}%'
            })

        processed_image = preprocess_for_disease_classifier(image_bytes)
        predictions = model.predict(processed_image, verbose=0)
        class_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][class_idx])
        disease_key = idx_to_class[class_idx]

        if disease_key in disease_info:
            disease_translations = disease_info[disease_key]
            disease_data = disease_translations.get(language) or disease_translations.get('en', {
                'name': disease_key.replace('___', ' - ').replace('_', ' '),
                'treatment': 'Consult an agricultural expert.',
                'prevention': 'Standard practices recommended.',
                'severity': 'unknown'
            })
        else:
            disease_data = {
                'name': disease_key.replace('___', ' - ').replace('_', ' '),
                'treatment': 'Consult an agricultural expert for specific treatment recommendations.',
                'prevention': 'Follow standard crop management practices and monitor plants regularly.',
                'severity': 'unknown'
            }

        if confidence < 0.70:
            top_2 = np.argsort(predictions[0])[-2:][::-1]
            possible = []
            for idx in top_2:
                d_key = idx_to_class[idx]
                d_name = d_key.replace('___', ' - ').replace('_', ' ')
                if d_key in disease_info:
                    d_t = disease_info[d_key]
                    d_name = (d_t.get(language) or d_t.get('en', {})).get('name', d_name)
                possible.append({'disease': d_name, 'confidence': f'{float(predictions[0][idx]) * 100:.1f}%'})
            unclear_messages = {
                'en': 'Unclear diagnosis. Please consult an agricultural expert.',
                'hi': 'अस्पष्ट निदान। कृपया कृषि विशेषज्ञ से परामर्श करें।',
                'kn': 'ಅಸ್ಪಷ್ಟ ರೋಗನಿರ್ಣಯ. ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.',
                'te': 'ಅಸ್ಪಷ್ಟಮೈನ ರೋಗನಿರ್ಧಾರಣ. ವ್ಯವಸಾಯ ನಿಪುಣುಲನು ಸಂಪ್ರದಿಂಚಂಡಿ.',
                'ta': 'தெளிவற்ற நோய் கண்டறிதல். விவசாய நிபுணரை அணுகவும்.',
                'ml': 'വ്യക്തമല്ലാത്ത രോഗനിർണയം. കാർഷിക വിദഗ്ധനെ സമീപിക്കുക.',
                'mr': 'अस्पष्ट निदान. कृषी तज्ञांचा सल्ला घ्या.',
                'bn': 'অস্পষ্ট রোগ নির্ণয়। কৃষি বিশেষজ্ঞের পরামর্শ নিন।',
                'gu': 'અસ્પષ્ટ નિદાન. કૃષિ નિષ્ણાતનો સંપર્ક કરો.'
            }
            return jsonify({
                'success': True, 'confident': False, 'not_plant': False,
                'message': unclear_messages.get(language, unclear_messages['en']),
                'top_confidence': f'{confidence * 100:.2f}%',
                'possible_diseases': possible,
                'recommendation': 'Please consult an agricultural expert or contact Kisan Call Centre: 1800-180-1551'
            })

        top_3 = np.argsort(predictions[0])[-3:][::-1]
        alts = [{
            'disease': idx_to_class[idx].replace('___', ' - ').replace('_', ' '),
            'confidence': f'{float(predictions[0][idx]) * 100:.1f}%'
        } for idx in top_3[1:]]

        return jsonify({
            'success': True, 'confident': True, 'not_plant': False,
            'disease': disease_data['name'],
            'confidence': f'{confidence * 100:.2f}%',
            'confidence_score': confidence,
            'severity': disease_data.get('severity', 'unknown'),
            'treatment': disease_data['treatment'],
            'prevention': disease_data['prevention'],
            'organic_treatment': disease_data.get('organic_treatment', 'Not available'),
            'recommended_insecticide_pesticide': disease_data.get('recommended_insecticide_pesticide', 'Not available'),
            'alternative_predictions': alts
        })

    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'error': f'Internal server error: {e}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'model_loaded': model is not None, 'num_classes': len(class_indices)})

@app.route('/classes', methods=['GET'])
def get_classes():
    classes_list = sorted([k.replace('___', ' - ').replace('_', ' ') for k in class_indices])
    return jsonify({'classes': classes_list, 'count': len(classes_list)})


# ============================================================
# ROUTES — Farmer Chat (prefixed /chatbot/)
# ============================================================

@app.route('/chatbot/chat', methods=['POST'])
def chat():
    data = request.json
    user_text = data.get('text', '')
    lang = data.get('lang', 'en')
    if not user_text:
        return jsonify({'reply': 'I am listening.'})

    translated_en = translate_cached(user_text, 'en')
    concerning_keywords = ['die', 'suicide', 'kill', 'help', 'emergency', 'danger']
    is_potentially_critical = any(kw in user_text.lower() for kw in concerning_keywords)

    emotion = 'neutral'
    polarity = 0
    severity_analysis = {'severity': 'low', 'is_suicidal': False, 'is_self_harm': False}

    try:
        futures = {}
        futures['emotion'] = executor.submit(analyze_emotion_with_ai, user_text, translated_en)
        futures['sentiment'] = executor.submit(analyze_sentiment_huggingface, translated_en)
        if is_potentially_critical:
            futures['severity'] = executor.submit(analyze_severity_with_ai, user_text, translated_en)

        try:
            emotion = futures['emotion'].result(timeout=5) or 'neutral'
        except:
            emotion = 'neutral'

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
        polarity = TextBlob(translated_en).sentiment.polarity

    is_critical = severity_analysis.get('is_suicidal') or severity_analysis.get('is_self_harm')
    severity_level = severity_analysis.get('severity', 'low')

    if severity_level == 'critical':
        emotion, polarity = 'distressed', -0.95
    elif severity_level == 'high':
        emotion, polarity = 'distressed', -0.80
    elif is_critical:
        emotion, polarity = 'distressed', -0.85
    elif polarity < -0.5:
        emotion = 'sad'
    elif polarity > 0.5:
        emotion = 'hopeful'

    try:
        ai_reply = generate_ai_reply(user_text, translated_en, lang, emotion)
    except Exception as e:
        return jsonify({'error': 'Could not generate reply. Please try again.'}), 503

    is_emergency = is_critical or severity_level in ['critical', 'high'] or any(
        kw in user_text.lower() for kw in ['help', 'emergency', 'urgent', 'danger']
    )

    helpline_local = ''
    if is_critical or severity_level in ['critical', 'high']:
        helpline_en = 'You are not alone. Please call 1800-599-0019 to talk to someone.'
        try:
            helpline_local = '\n\n' + translate_cached(helpline_en, lang)
        except:
            helpline_local = '\n\n' + helpline_en

    final_reply = ai_reply + helpline_local

    def save_to_db():
        try:
            with app.app_context():
                record = ChatHistory(
                    user_message=user_text,
                    bot_reply=final_reply,
                    language=lang,
                    sentiment_score=polarity,
                    emotion=emotion,
                    is_emergency=is_emergency or is_critical or severity_level in ['critical', 'high'],
                )
                db.session.add(record)
                db.session.commit()
        except Exception as e:
            print(f"DB error: {e}")

    threading.Thread(target=save_to_db, daemon=True).start()

    return jsonify({
        'reply': final_reply,
        'sentiment_score': polarity,
        'emotion': emotion,
        'is_emergency': is_emergency or is_critical or severity_level in ['critical', 'high'],
        'is_critical': is_critical or severity_level in ['critical', 'high'],
        'severity_level': severity_level,
    })


@app.route('/chatbot/tts', methods=['POST'])
def tts():
    data = request.json or {}
    text = data.get('text', '')
    lang = data.get('lang', 'en')
    if not text:
        return jsonify({'error': 'no text provided'}), 400
    primary = str(lang).split('-')[0]
    try:
        tts_obj = gTTS(text=text, lang=primary)
        buf = io.BytesIO()
        tts_obj.write_to_fp(buf)
        buf.seek(0)
        return send_file(buf, mimetype='audio/mpeg', as_attachment=False, download_name='speech.mp3')
    except Exception:
        for fallback in ('hi', 'en'):
            if fallback == primary:
                continue
            try:
                tts_obj = gTTS(text=text, lang=fallback)
                buf = io.BytesIO()
                tts_obj.write_to_fp(buf)
                buf.seek(0)
                return send_file(buf, mimetype='audio/mpeg', as_attachment=False, download_name='speech.mp3')
            except Exception:
                continue
    return jsonify({'error': 'tts_failed'}), 500


@app.route('/chatbot/chat-history', methods=['GET'])
def chat_history():
    try:
        limit = request.args.get('limit', 50, type=int)
        records = ChatHistory.query.order_by(ChatHistory.timestamp.desc()).limit(limit).all()
        return jsonify([r.to_dict() for r in reversed(records)])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/emergency-helplines', methods=['GET'])
def emergency_helplines():
    try:
        lang = request.args.get('lang', 'en')
        lat = request.args.get('lat', type=float)
        lon = request.args.get('lon', type=float)

        helplines = EmergencyContact.query.filter_by(language=lang).all()
        helplines_data = [h.to_dict() for h in helplines] if helplines else [
            {'id': 1, 'country': 'India', 'helpline_name': 'AASRA Mental Health Support', 'helpline_number': '9820466726', 'helpline_url': 'https://www.aasra.info', 'language': lang},
            {'id': 2, 'country': 'India', 'helpline_name': 'iCALL Helpline', 'helpline_number': '9152987821', 'helpline_url': 'https://icallhelpline.org', 'language': lang},
            {'id': 3, 'country': 'India', 'helpline_name': 'Vandrevala Foundation', 'helpline_number': '9999666555', 'helpline_url': 'https://vandrevalafoundation.com', 'language': lang},
        ]

        state_name = None
        nearest_police = None
        if lat and lon:
            try:
                r = requests.get('https://nominatim.openstreetmap.org/reverse',
                                 params={'format': 'jsonv2', 'lat': lat, 'lon': lon}, timeout=5)
                if r.status_code == 200:
                    address = r.json().get('address', {})
                    state_name = address.get('state') or address.get('region') or address.get('county')
            except:
                pass

        return jsonify({'state': state_name, 'helplines': helplines_data, 'nearest_police': nearest_police})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/init-helplines', methods=['POST'])
def init_helplines():
    try:
        EmergencyContact.query.delete()
        helplines = [
            EmergencyContact(country='India', helpline_name='AASRA Mental Health Support', helpline_number='9820466726', helpline_url='https://www.aasra.info', language='en'),
            EmergencyContact(country='India', helpline_name='iCall Helpline', helpline_number='9152987821', helpline_url='https://www.icallhelpline.org', language='en'),
            EmergencyContact(country='India', helpline_name='Vandrevala Foundation', helpline_number='9999 666 555', helpline_url='https://www.vandrevalafoundation.com', language='en'),
        ]
        for h in helplines:
            db.session.add(h)
        db.session.commit()
        return jsonify({'status': 'helplines initialized'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/nearby-services', methods=['POST'])
def nearby_services():
    try:
        data = request.json or {}
        lat = data.get('lat')
        lon = data.get('lon')
        service_type = data.get('service_type', 'hospital')
        radius = data.get('radius', 5)
        if not lat or not lon:
            return jsonify({'error': 'latitude and longitude required'}), 400
        import re
        overpass_queries = {
            'hospital': '[amenity=hospital]', 'health_center': '[amenity=clinic|amenity=doctors]',
            'police': '[amenity=police]', 'fire': '[amenity=fire_station]',
        }
        query_tag = overpass_queries.get(service_type, overpass_queries['hospital'])
        nearby = []
        try:
            bbox_delta = radius / 111.0
            bbox = f"{lat-bbox_delta},{lon-bbox_delta},{lat+bbox_delta},{lon+bbox_delta}"
            response = requests.get('https://overpass-api.de/api/interpreter',
                                    params={'data': f'[bbox:{bbox}];({query_tag};);out center;'}, timeout=5)
            if response.status_code == 200:
                for line in response.text.split('\n'):
                    if '<node' in line and 'lat=' in line and 'lon=' in line:
                        try:
                            lm = re.search(r'lat="([\d.-]+)"', line)
                            lonm = re.search(r'lon="([\d.-]+)"', line)
                            if lm and lonm:
                                plat, plon = float(lm.group(1)), float(lonm.group(1))
                                nearby.append({'name': service_type.title(), 'lat': plat, 'lon': plon,
                                               'distance_km': haversine(lat, lon, plat, plon)})
                        except:
                            pass
        except:
            pass
        if not nearby:
            facility_map = {
                'hospital': [{'name': 'Apollo Hospitals', 'phone': '104'}, {'name': 'Max Health Care', 'phone': '108'}],
                'police': [{'name': 'Police Control Room', 'phone': '100'}],
            }
            for i, fac in enumerate(facility_map.get(service_type, facility_map['hospital'])[:5]):
                nearby.append({'name': fac['name'], 'lat': lat + 0.01*(i-1), 'lon': lon + 0.01*(i-1),
                               'distance_km': 1.2 + i*0.8, 'phone': fac.get('phone', '')})
        return jsonify({'service_type': service_type, 'user_location': {'lat': lat, 'lon': lon},
                        'nearby': sorted(nearby, key=lambda x: x['distance_km'])[:5]}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/analyze', methods=['POST'])
def analyze():
    try:
        data = request.json or {}
        text = data.get('text', '')
        if not text:
            return jsonify({'error': 'no text provided'}), 400
        translated_en = GoogleTranslator(source='auto', target='en').translate(text)
        return jsonify(analyze_severity_with_ai(text, translated_en)), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/translate', methods=['POST'])
def translate_route():
    try:
        data = request.json or {}
        text = data.get('text', '')
        target = data.get('target', 'en')
        if not text:
            return jsonify({'error': 'no text provided'}), 400
        translated = GoogleTranslator(source='auto', target=target).translate(text)
        return jsonify({'translated': translated}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/chatbot/speech-to-text', methods=['POST'])
def speech_to_text():
    try:
        # Try to import google_speech_handler from the farmer_chat backend
        import sys as _s
        chat_backend = os.path.join(BASE_DIR, 'farmer_chat-master', 'backend')
        if chat_backend not in _s.path:
            _s.path.insert(0, chat_backend)
        from google_speech_handler import transcribe_audio
        if 'file' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        audio_file = request.files['file']
        language = request.form.get('language', 'en')
        if not audio_file or audio_file.filename == '':
            return jsonify({'error': 'Empty audio file'}), 400
        result = transcribe_audio(audio_file.read(), language)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e), 'transcript': ''}), 500


@app.route('/chatbot/sentiment-history', methods=['GET'])
def sentiment_history():
    try:
        limit = request.args.get('limit', 50, type=int)
        records = ChatHistory.query.order_by(ChatHistory.timestamp.desc()).limit(limit).all()
        from collections import Counter
        stats = {
            'total_messages': len(records),
            'average_sentiment': round(sum(r.sentiment_score or 0 for r in records) / len(records), 2) if records else 0,
            'emotion_breakdown': dict(Counter(r.emotion for r in records if r.emotion)),
            'messages': [{
                'user_message': r.user_message[:100],
                'sentiment_score': r.sentiment_score,
                'emotion': r.emotion,
                'is_emergency': r.is_emergency,
                'timestamp': r.timestamp.isoformat() if r.timestamp else None
            } for r in records[:10]]
        }
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================
# ROUTES — Government Schemes & Loans
# ============================================================

@app.route('/api/recommend/schemes', methods=['POST'])
def recommend_schemes():
    try:
        data = request.json or {}
        validation = validate_farmer_input(data)
        if not validation['isValid']:
            return jsonify({'success': False, 'error': 'Invalid input', 'details': validation['errors']}), 400
        farmer_data = sanitize_govt_input(data)
        recommendations = match_schemes(farmer_data)
        return jsonify({
            'success': True,
            'language': farmer_data.get('language', 'en'),
            'farmerInput': {
                'cropType': farmer_data['cropType'],
                'detectedDisease': farmer_data.get('detectedDisease') or 'Not specified',
                'lossType': farmer_data['lossType'],
                'lossSeverity': farmer_data['lossSeverity'],
                'state': farmer_data['state'],
                'landholdingCategory': farmer_data.get('landholdingCategory') or 'Not specified'
            },
            'totalRecommendations': len(recommendations),
            'recommendations': recommendations,
            'systemDisclaimer': 'This is an advisory system only. Final eligibility depends on government authorities.',
            'note': 'This system does not collect Aadhaar, bank account numbers, or biometric data.',
            'moreInfo': 'For complete details, visit the official government portal.'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': 'Internal server error', 'details': str(e)}), 500


@app.route('/api/recommend/loans', methods=['POST'])
def recommend_loans():
    try:
        data = request.json or {}
        validation = validate_farmer_input(data)
        if not validation['isValid']:
            return jsonify({'success': False, 'error': 'Invalid input', 'details': validation['errors']}), 400
        farmer_data = sanitize_govt_input(data)
        recommendations = match_loans(farmer_data)
        return jsonify({
            'success': True,
            'language': farmer_data.get('language', 'en'),
            'farmerInput': {
                'cropType': farmer_data['cropType'],
                'detectedDisease': farmer_data.get('detectedDisease') or 'Not specified',
                'lossType': farmer_data['lossType'],
                'lossSeverity': farmer_data['lossSeverity'],
                'state': farmer_data['state'],
                'landholdingCategory': farmer_data.get('landholdingCategory') or 'Not specified'
            },
            'totalRecommendations': len(recommendations),
            'recommendations': recommendations,
            'systemDisclaimer': 'This is an advisory system only. Final eligibility depends on government authorities.',
            'note': 'This system does not collect Aadhaar, bank account numbers, or biometric data.',
            'moreInfo': 'For complete details, visit the official government portal.'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': 'Internal server error', 'details': str(e)}), 500




# ============================================================
# ROUTES — Expert Recommendations  (prefix: /expert)
# ============================================================

@app.route('/expert/health', methods=['GET'])
def expert_health():
    from expert_config import Config as ExpertConfig
    return jsonify({
        'status': 'healthy',
        'service': 'Agriculture Expert Recommendation System',
        'version': '2.0.0',
        'api_key_configured': bool(ExpertConfig.OPENWEATHER_API_KEY),
    })


@app.route('/expert/weather-advisory', methods=['GET'])
def expert_weather_advisory():
    location = request.args.get('location', '').strip()
    language = request.args.get('lang', 'en').lower()
    send_sms_to = request.args.get('send_sms', '').strip()

    if not location:
        return jsonify({'success': False, 'error': 'Missing required parameter: location'}), 400
    if language not in ['en', 'hi']:
        language = 'en'

    weather_data = _expert_weather.get_weather(location)
    if not weather_data.get('success'):
        return jsonify(weather_data), 400

    advisory = _expert_advisory.generate_advisory(weather_data)
    response = {
        'success': True,
        'location': location,
        'city': weather_data.get('city'),
        'weather': {
            'temperature': weather_data.get('temperature'),
            'feels_like': weather_data.get('feels_like'),
            'humidity': weather_data.get('humidity'),
            'rainfall': weather_data.get('rainfall'),
            'wind_speed': weather_data.get('wind_speed'),
            'description': weather_data.get('description'),
        },
        'advisory': {
            'type': advisory.get('advisory_type'),
            'message': advisory.get(f'message_{language}'),
            'language': language,
            'thresholds': advisory.get('conditions', {}),
        }
    }
    if send_sms_to:
        sms_result = _expert_sms.send_sms(send_sms_to, advisory.get(f'message_{language}'), language)
        response['sms_status'] = sms_result
    return jsonify(response)


@app.route('/expert/seasonal-advisory', methods=['GET'])
def expert_seasonal_advisory():
    month_str = request.args.get('month', '').strip()
    language = request.args.get('lang', 'en').lower()
    send_sms_to = request.args.get('send_sms', '').strip()

    month = None
    if month_str:
        try:
            month = int(month_str)
            if not 1 <= month <= 12:
                return jsonify({'success': False, 'error': 'Month must be between 1 and 12.'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': 'Month must be a number between 1 and 12.'}), 400
    if language not in ['en', 'hi']:
        language = 'en'

    advisory = _expert_seasonal.get_seasonal_advisory(month=month, lang=language)
    if not advisory.get('success'):
        return jsonify(advisory), 400

    response = {
        'success': True,
        'current_month': advisory.get('month'),
        'season': advisory.get('season'),
        'season_name': advisory.get('season_name'),
        'planting_period': advisory.get('planting_period'),
        'harvesting_period': advisory.get('harvesting_period'),
        'recommended_crops': advisory.get('recommended_crops'),
        'message': advisory.get('message'),
        'language': language,
    }
    if send_sms_to:
        sms_result = _expert_sms.send_sms(send_sms_to, advisory.get('message'), language)
        response['sms_status'] = sms_result
    return jsonify(response)


@app.route('/expert/api/crop-recommendations', methods=['GET', 'POST'])
def expert_crop_recommendations():
    payload = request.get_json(silent=True) or {}

    def _get(key, default=''):
        v = request.args.get(key)
        if v is None:
            v = payload.get(key, default)
        return str(v).strip() if v is not None else ''

    month_str   = _get('month', '')
    soil_type   = _get('soil_type', 'loamy').lower()
    ph_str      = _get('ph', '6.5')
    water_source = _get('water_source', 'canal').lower()
    budget      = _get('budget', 'medium').lower()
    additional_info = _get('additional_info', '')
    language    = _get('lang', 'en').lower()

    try:
        month = int(month_str) if month_str else datetime.now().month
        if not 1 <= month <= 12:
            return jsonify({'success': False, 'error': 'Month must be between 1 and 12.'}), 400
    except ValueError:
        return jsonify({'success': False, 'error': 'Month must be a valid number.'}), 400

    try:
        ph = float(ph_str) if ph_str else 6.5
        if not 0.0 <= ph <= 14.0:
            return jsonify({'success': False, 'error': 'pH must be between 0.0 and 14.0.'}), 400
    except ValueError:
        return jsonify({'success': False, 'error': 'pH must be a valid decimal number.'}), 400

    supported_langs = ['en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'bn', 'gu']
    if language not in supported_langs:
        language = 'en'
    if soil_type not in ['clay', 'sandy', 'loamy', 'silty']:
        soil_type = 'loamy'
    if water_source not in ['borewell', 'canal', 'rainfed', 'drip']:
        water_source = 'canal'
    if budget not in ['low', 'medium', 'high']:
        budget = 'medium'

    recommendations = _expert_crop_rec.get_recommendations(
        month=month, soil_type=soil_type, ph=ph,
        water_source=water_source, budget=budget,
        lang=language, additional_info=additional_info,
    )
    return jsonify(recommendations)


@app.route('/expert/price-advisory', methods=['GET'])
def expert_price_advisory():
    crops_str = request.args.get('crops', '').strip()
    language = request.args.get('lang', 'en').lower()
    send_sms_to = request.args.get('send_sms', '').strip()

    crops = [c.strip() for c in crops_str.split(',') if c.strip()] if crops_str else None
    if language not in ['en', 'hi']:
        language = 'en'

    advisory = _expert_market.get_price_advisory(crops=crops, lang=language)
    if not advisory.get('success'):
        return jsonify(advisory), 400

    response = {
        'success': True,
        'last_updated': advisory.get('last_updated'),
        'total_crops': advisory.get('total_crops'),
        'top_gainers': advisory.get('top_gainers'),
        'top_losers': advisory.get('top_losers'),
        'all_prices': advisory.get('all_prices'),
        'message': advisory.get('message'),
        'language': language,
    }
    if send_sms_to:
        sms_result = _expert_sms.send_sms(send_sms_to, advisory.get('message'), language)
        response['sms_status'] = sms_result
    return jsonify(response)


@app.route('/expert/send-sms', methods=['POST'])
@app.route('/expert/api/sms/send', methods=['POST'])
def expert_send_sms():
    data = request.get_json() or {}
    phone = data.get('phone', '').strip()
    message = data.get('message', '').strip()
    if not phone:
        return jsonify({'success': False, 'error': 'Missing required field: phone'}), 400
    if not message:
        return jsonify({'success': False, 'error': 'Missing required field: message'}), 400
    result = _expert_sms.send_sms(phone, message)
    if result.get('success'):
        return jsonify({
            'status': 'SENT', 'delivery': 'SIMULATED',
            'message_id': result.get('message_id'),
            'phone': result.get('phone_number'),
            'timestamp': result.get('timestamp'),
            'note': 'This is a dummy SMS. No real message was sent.'
        })
    return jsonify({'status': 'FAILED', 'error': result.get('error')}), 400


@app.route('/expert/api/sms/history', methods=['GET'])
def expert_sms_history():
    limit = request.args.get('limit', 50, type=int)
    phone = request.args.get('phone', '').strip()
    messages = _expert_sms.get_messages_by_phone(phone) if phone else _expert_sms.get_message_history(limit)
    return jsonify({'success': True, 'count': len(messages), 'messages': messages})


@app.route('/expert/api/weather', methods=['GET'])
def expert_get_weather():
    location = request.args.get('location', '').strip()
    if not location:
        return jsonify({'success': False, 'error': 'Missing required parameter: location.'}), 400
    weather_data = _expert_weather.get_weather(location)
    return jsonify(weather_data) if weather_data.get('success') else (jsonify(weather_data), 400)


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    print("\n" + "="*60)
    print("KrishiMitra Unified Backend API Ready!")
    print("="*60)
    print(f"Disease model classes: {len(class_indices)}")
    print(f"Diseases in database: {len(disease_info)}")
    print("\nAPI Endpoints:")
    print("  POST /predict                       - Disease detection")
    print("  POST /chatbot/chat                  - Farmer chat")
    print("  POST /chatbot/tts                   - Text to speech")
    print("  GET  /chatbot/chat-history          - Chat history")
    print("  POST /api/recommend/schemes         - Govt schemes")
    print("  POST /api/recommend/loans           - Loan recommendations")
    print("  GET  /expert/weather-advisory       - Weather advisory")
    print("  GET  /expert/seasonal-advisory      - Seasonal advisory")
    print("  GET  /expert/price-advisory         - Market price advisory")
    print("  POST /expert/api/crop-recommendations - Crop recommendations")
    print("  GET  /health                        - Health check")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)