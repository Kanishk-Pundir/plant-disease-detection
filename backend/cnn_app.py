from flask import Flask, request, jsonify
from flask_cors import CORS
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.efficientnet import preprocess_input as efficientnet_preprocess
import numpy as np
from PIL import Image
import io
import json
import os

app = Flask(__name__)
CORS(app)

print("="*60)
print("KrishiMitra Backend - Starting...")
print("="*60)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANT_DETECTOR_PATH = os.path.join(BASE_DIR, 'models', 'plant_detector_model.h5')
PLANT_CLASSES_PATH = os.path.join(BASE_DIR, 'models', 'plant_detector_classes.json')
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'crop_disease_efficientnet.keras')
CLASS_INDICES_PATH = os.path.join(BASE_DIR, 'models', 'class_indices.json')

print(f"\nProject root: {BASE_DIR}")
print(f"Disease model path: {MODEL_PATH}")
print(f"Plant detector path: {PLANT_DETECTOR_PATH}")

# Check required files
for path, name in [
    (MODEL_PATH, 'Disease model'),
    (CLASS_INDICES_PATH, 'Class indices'),
    (PLANT_DETECTOR_PATH, 'Plant detector model'),
    (PLANT_CLASSES_PATH, 'Plant detector classes')
]:
    if not os.path.exists(path):
        print(f"\n❌ ERROR: {name} not found at {path}")
        exit(1)

print("\n✓ All required files found")

# ============================================================
# TWO SEPARATE PREPROCESSING FUNCTIONS - THIS IS THE KEY FIX
# ============================================================

def preprocess_for_plant_detector(image_bytes):
    """
    MobileNetV2 preprocessing - standard rescale 1./255
    Used ONLY for the plant detector binary classifier
    """
    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img = img.resize((224, 224))
        img_array = np.array(img, dtype=np.float32) / 255.0  # MobileNetV2 normalization
        img_array = np.expand_dims(img_array, axis=0)
        return img_array
    except Exception as e:
        raise ValueError(f"Error processing image for plant detector: {str(e)}")


def preprocess_for_disease_classifier(image_bytes):
    """
    EfficientNetB0 preprocessing - uses preprocess_input (NOT divide by 255)
    Used ONLY for the disease classification model
    """
    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img = img.resize((224, 224))
        img_array = np.array(img, dtype=np.float32)      # No division here
        img_array = efficientnet_preprocess(img_array)    # EfficientNet handles its own normalization
        img_array = np.expand_dims(img_array, axis=0)
        return img_array
    except Exception as e:
        raise ValueError(f"Error processing image for disease classifier: {str(e)}")


# ============================================================
# LOAD MODELS
# ============================================================

print("\nLoading plant detector model...")
try:
    plant_detector = load_model(PLANT_DETECTOR_PATH)
    print("✓ Plant detector loaded!")
except Exception as e:
    print(f"❌ Error loading plant detector: {str(e)}")
    exit(1)

with open(PLANT_CLASSES_PATH, 'r') as f:
    plant_class_indices = json.load(f)

plant_idx = plant_class_indices.get('plant', 1)
print(f"✓ Plant class index: {plant_idx}")

print("\nLoading disease classifier model...")
try:
    model = load_model(MODEL_PATH)
    print("✓ Disease model loaded successfully!")
except Exception as e:
    print(f"❌ Error loading disease model: {str(e)}")
    exit(1)

print("Loading class indices...")
try:
    with open(CLASS_INDICES_PATH, 'r') as f:
        class_indices = json.load(f)
    idx_to_class = {v: k for k, v in class_indices.items()}
    print(f"✓ Loaded {len(class_indices)} classes")
except Exception as e:
    print(f"❌ Error loading class indices: {str(e)}")
    exit(1)

DISEASE_INFO_PATH = os.path.join(BASE_DIR, 'backend', 'disease_info.json')
if os.path.exists(DISEASE_INFO_PATH):
    print("Loading disease information...")
    with open(DISEASE_INFO_PATH, 'r', encoding='utf-8') as f:
        disease_info = json.load(f)
    print(f"✓ Loaded information for {len(disease_info)} diseases")
else:
    print("⚠️  Warning: disease_info.json not found. Using default responses.")
    disease_info = {}


def is_plant_image(image_bytes, threshold=0.6):
    """
    Check if the uploaded image is actually a plant.
    Uses MobileNetV2 preprocessing (rescale 1./255)
    Returns (is_plant: bool, confidence: float)
    """
    processed = preprocess_for_plant_detector(image_bytes)
    prediction = plant_detector.predict(processed, verbose=0)
    plant_probability = float(prediction[0][0])

    if plant_idx == 0:
        plant_probability = 1 - plant_probability

    is_plant = plant_probability >= threshold
    return is_plant, plant_probability


# ============================================================
# ROUTES
# ============================================================

@app.route('/')
def home():
    return jsonify({
        'message': 'KrishiMitra Crop Disease Detection API',
        'version': '1.0',
        'status': 'running',
        'model_loaded': True,
        'num_classes': len(class_indices)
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

        print(f"\nReceived image: {image_file.filename} | Language: {language}")

        # Read image bytes ONCE - reuse for both models
        image_bytes = image_file.read()
        print(f"Image size: {len(image_bytes)} bytes")

        # ---- STEP 1: Plant detection (MobileNetV2 preprocessing) ----
        print("Running plant detector...")
        is_plant, plant_confidence = is_plant_image(image_bytes)
        print(f"Plant detection: {is_plant} (confidence: {plant_confidence*100:.2f}%)")

        if not is_plant:
            not_plant_messages = {
                'en': 'This does not appear to be a plant image. Please upload a clear photo of a plant leaf for disease detection.',
                'hi': 'यह पौधे की तस्वीर नहीं लगती है। कृपया रोग की पहचान के लिए पौधे की पत्ती की स्पष्ट तस्वीर अपलोड करें।',
                'kn': 'ಇದು ಸಸ್ಯದ ಚಿತ್ರವಾಗಿ ಕಾಣುತ್ತಿಲ್ಲ. ರೋಗ ಪತ್ತೆಗಾಗಿ ದಯವಿಟ್ಟು ಸಸ್ಯದ ಎಲೆಯ ಸ್ಪಷ್ಟ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
                'te': 'ఇది మొక్క చిత్రంగా కనిపించడం లేదు. దయచేసి వ్యాధి గుర్తింపు కోసం ఆకు యొక్క స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి.',
                'ta': 'இது தாவர படமாக தெரியவில்லை. நோய் கண்டறிதலுக்கு தாவர இலையின் தெளிவான புகைப்படத்தை பதிவேற்றவும்.',
                'ml': 'ഇത് ഒരു സസ്യ ചിത്രമായി തോന്നുന്നില്ല. രോഗ നിർണ്ണയത്തിനായി ദയവായി ഒരു സസ്യ ഇലയുടെ വ്യക്തമായ ഫോട്ടോ അപ്‌ലോഡ് ചെയ്യുക.',
                'mr': 'हे वनस्पतीचे चित्र वाटत नाही. रोग ओळखण्यासाठी कृपया वनस्पतीच्या पानाचा स्पष्ट फोटो अपलोड करा.',
                'bn': 'এটি গাছের ছবি বলে মনে হচ্ছে না। রোগ সনাক্তকরণের জন্য দয়া করে একটি গাছের পাতার স্পষ্ট ছবি আপলোড করুন।',
                'gu': 'આ છોડની છબી લાગતી નથી. રોગ શોધ માટે કૃપા કરીને છોડના પાંદડાનો સ્પષ્ટ ફોટો અપલોડ કરો.'
            }
            return jsonify({
                'success': True,
                'confident': False,
                'not_plant': True,
                'message': not_plant_messages.get(language, not_plant_messages['en']),
                'plant_confidence': f'{plant_confidence*100:.2f}%'
            })

        # ---- STEP 2: Disease classification (EfficientNet preprocessing) ----
        print("Running disease classifier...")
        processed_image = preprocess_for_disease_classifier(image_bytes)
        predictions = model.predict(processed_image, verbose=0)

        class_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][class_idx])
        disease_key = idx_to_class[class_idx]

        print(f"Predicted: {disease_key} | Confidence: {confidence * 100:.2f}%")

        # Get disease info in selected language
        if disease_key in disease_info:
            disease_translations = disease_info[disease_key]
            if language in disease_translations:
                disease_data = disease_translations[language]
            else:
                disease_data = disease_translations.get('en', {
                    'name': disease_key.replace('___', ' - ').replace('_', ' '),
                    'treatment': 'Translation not available. Consult agricultural expert.',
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

        # ---- STEP 3: Low confidence - return unclear diagnosis ----
        if confidence < 0.70:
            top_2_indices = np.argsort(predictions[0])[-2:][::-1]
            possible_diseases = []
            for idx in top_2_indices:
                d_key = idx_to_class[idx]
                d_name = d_key.replace('___', ' - ').replace('_', ' ')
                if d_key in disease_info:
                    d_translations = disease_info[d_key]
                    if language in d_translations:
                        d_name = d_translations[language].get('name', d_name)
                    elif 'en' in d_translations:
                        d_name = d_translations['en'].get('name', d_name)
                possible_diseases.append({
                    'disease': d_name,
                    'confidence': f'{float(predictions[0][idx]) * 100:.1f}%'
                })

            unclear_messages = {
                'en': 'Unclear diagnosis. The system cannot confidently identify the disease. Please consult an agricultural expert.',
                'hi': 'अस्पष्ट निदान। कृपया कृषि विशेषज्ञ से परामर्श करें।',
                'kn': 'ಅಸ್ಪಷ್ಟ ರೋಗನಿರ್ಣಯ. ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.',
                'te': 'అస్పష్టమైన రోగనిర్ధారణ. వ్యవసాయ నిపుణులను సంప్రదించండి.',
                'ta': 'தெளிவற்ற நோய் கண்டறிதல். விவசாய நிபுணரை அணுகவும்.',
                'ml': 'വ്യക്തമല്ലാത്ത രോഗനിർണയം. കാർഷിക വിദഗ്ധനെ സമീപിക്കുക.',
                'mr': 'अस्पष्ट निदान. कृषी तज्ञांचा सल्ला घ्या.',
                'bn': 'অস্পষ্ট রোগ নির্ণয়। কৃষি বিশেষজ্ঞের পরামর্শ নিন।',
                'gu': 'અસ્પષ્ટ નિદાન. કૃષિ નિષ્ણાતનો સંપર્ક કરો.'
            }

            return jsonify({
                'success': True,
                'confident': False,
                'not_plant': False,
                'message': unclear_messages.get(language, unclear_messages['en']),
                'top_confidence': f'{confidence * 100:.2f}%',
                'possible_diseases': possible_diseases,
                'recommendation': 'Please consult an agricultural expert or contact Kisan Call Centre: 1800-180-1551'
            })

        # ---- STEP 4: High confidence - return full diagnosis ----
        top_3_idx = np.argsort(predictions[0])[-3:][::-1]
        alternative_predictions = []
        for idx in top_3_idx[1:]:
            alt_disease_key = idx_to_class[idx]
            alternative_predictions.append({
                'disease': alt_disease_key.replace('___', ' - ').replace('_', ' '),
                'confidence': f'{float(predictions[0][idx]) * 100:.1f}%'
            })

        print("✓ Prediction successful\n")
        return jsonify({
            'success': True,
            'confident': True,
            'not_plant': False,
            'disease': disease_data['name'],
            'confidence': f'{confidence * 100:.2f}%',
            'confidence_score': confidence,
            'severity': disease_data.get('severity', 'unknown'),
            'treatment': disease_data['treatment'],
            'prevention': disease_data['prevention'],
            'organic_treatment': disease_data.get('organic_treatment', 'Not available'),
            'recommended_insecticide_pesticide': disease_data.get('recommended_insecticide_pesticide', 'Not available'),
            'alternative_predictions': alternative_predictions
        })

    except ValueError as ve:
        print(f"❌ Value Error: {str(ve)}\n")
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        print(f"❌ Error: {str(e)}\n")
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'model_loaded': model is not None,
        'num_classes': len(class_indices)
    })


@app.route('/classes', methods=['GET'])
def get_classes():
    classes_list = [key.replace('___', ' - ').replace('_', ' ') for key in class_indices.keys()]
    return jsonify({
        'classes': sorted(classes_list),
        'count': len(classes_list)
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print("KrishiMitra Backend API Ready!")
    print("="*60)
    print(f"Disease model classes: {len(class_indices)}")
    print(f"Diseases in database: {len(disease_info)}")
    print("="*60)
    print("\nAPI Endpoints:")
    print("  GET  /          - API info")
    print("  POST /predict   - Predict disease from image")
    print("  GET  /health    - Health check")
    print("  GET  /classes   - List all classes")
    print("="*60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)