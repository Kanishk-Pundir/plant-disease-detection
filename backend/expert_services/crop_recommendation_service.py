import os
import json
from datetime import datetime
from typing import List, Dict, Any

class CropRecommendationService:
    # Phase Titles
    PHASE_TITLES = {
        1: {
            "en": "Land Preparation & Sowing", "hi": "भूमि की तैयारी और बुवाई", "kn": "ಭೂಮಿ ಸಿದ್ಧತೆ ಮತ್ತು ಬಿತ್ತನೆ",
            "te": "భూమి తయారీ మరియు విత్తడం", "ta": "நிலம் தயாரித்தல் மற்றும் விதைப்பு", "ml": "നിലമൊരുക്കലും വിതയ്ക്കലും",
            "mr": "जमीन तयार करणे आणि पेरणी", "bn": "জমি প্রস্তুতকরণ এবং বপন", "gu": "જમીનની તૈયારી અને વાવણી"
        },
        2: {
            "en": "Early Care & Weeding", "hi": "प्रारंभिक देखभाल और निराई", "kn": "ಆರಂಭಿಕ ಆರೈಕೆ ಮತ್ತು ಕಳೆ ಕೀಳುವುದು",
            "te": "ప్రారంభ సంరక్షణ మరియు కలుపు తీయుట", "ta": "ஆரம்ப பராமரிப்பு மற்றும் களை எடுத்தல்", "ml": "ആദ്യകാല പരിചരണവും കളനാശിനിയും",
            "mr": "सुरुवातीची काळजी आणि खुरपणी", "bn": "প্রাথমিক যত্ন এবং নিড়ানি", "gu": "શરૂઆતની સંભાળ અને નિંદામણ"
        },
        3: {
            "en": "Irrigation & Fertilization", "hi": "सिंचाई और उर्वरक प्रबंधन", "kn": "ನೀರಾವರಿ ಮತ್ತು ರಸಗೊಬ್ಬರ ನಿರ್ವಹಣೆ",
            "te": "నీటిపారుదల మరియు ఎరువుల యాజమాన్యం", "ta": "நீர்ப்பாசனம் மற்றும் உர மேலாண்மை", "ml": "നനയ്ക്കലും വളപ്രയോഗവും",
            "mr": "पाणी आणि खत व्यवस्थापन", "bn": "সেচ এবং সার প্রয়োগ", "gu": "પિયત અને ખાતર વ્યવસ્થાપન"
        },
        4: {
            "en": "Pest & Disease Monitoring", "hi": "कीट और रोग नियंत्रण", "kn": "ಕೀಟ ಮತ್ತು ರೋಗ ನಿಯಂತ್ರಣ",
            "te": "తెగుళ్లు మరియు వ్యాధుల నివారణ", "ta": "பூச்சி மற்றும் நோய் மேலாண்மை", "ml": "കീടരോഗ നിയന്ത്രണം",
            "mr": "कीड आणि रोग नियंत्रण", "bn": "পোকা এবং রোগ দমন", "gu": "જીવાત અને રોગ નિયંત્રણ"
        },
        5: {
            "en": "Harvesting & Storage", "hi": "फसल की कटाई और भंडारण", "kn": "ಕಟಾವು ಮತ್ತು ಶೇಖರಣೆ",
            "te": "కోత మరియు నిల్వ", "ta": "அறுவடை மற்றும் சேமிப்பு", "ml": "விളവെടുപ്പും സംഭരണവും",
            "mr": "कापणी आणि साठवण", "bn": "فصل কাটা ও সংগ্রহ", "gu": "લણણી અને સંગ્રહ"
        }
    }

    # Month Names
    MONTH_NAMES = {
        1: {"en": "January", "hi": "जनवरी", "kn": "ಜನವರಿ", "te": "జనవరి", "ta": "ஜனவரி", "ml": "ജനുവരി", "mr": "जानेवारी", "bn": "জানুয়ারী", "gu": "જાન્યુઆરી"},
        2: {"en": "February", "hi": "फरवरी", "kn": "ಫೆಬ್ರವರಿ", "te": "ఫిబ్రవరి", "ta": "பிப்ரவரி", "ml": "ഫെബ്രുവരി", "mr": "फेब्रुवारी", "bn": "ফেব্রুয়ারী", "gu": "ફેબ્રુઆરી"},
        3: {"en": "March", "hi": "मार्च", "kn": "ಮಾರ್ಚ್", "te": "మార్చి", "ta": "மார்ச்", "ml": "മാർച്ച്", "mr": "मार्च", "bn": "মার্চ", "gu": "માર્ચ"},
        4: {"en": "April", "hi": "अप्रैल", "kn": "ಏಪ್ರಿಲ್", "te": "ఏప్రిల్", "ta": "ஏப்ரல்", "ml": "ഏപ്രിൽ", "mr": "एप्रिल", "bn": "এপ্রিল", "gu": "એપ્રિલ"},
        5: {"en": "May", "hi": "मई", "kn": "ಮೇ", "te": "మే", "ta": "மே", "ml": "മേയ്", "mr": "मे", "bn": "মে", "gu": "મે"},
        6: {"en": "June", "hi": "जून", "kn": "ಜೂನ್", "te": "జూన్", "ta": "ஜூன்", "ml": "ജൂൺ", "mr": "जून", "bn": "জুন", "gu": "જૂન"},
        7: {"en": "July", "hi": "जुलाई", "kn": "ಜುಲೈ", "te": "జూలై", "ta": "ஜூலை", "ml": "ജൂലൈ", "mr": "जुलै", "bn": "জুলাই", "gu": "જુલાઈ"},
        8: {"en": "August", "hi": "अगस्त", "kn": "ಆಗಸ್ಟ್", "te": "ఆగస్టు", "ta": "ஆகஸ்ட்", "ml": "ഓഗസ്റ്റ്", "mr": "ऑगस्ट", "bn": "আগস্ট", "gu": "ઓગસ્ટ"},
        9: {"en": "September", "hi": "सितंबर", "kn": "ಸೆಪ್ಟೆಂಬರ್", "te": "సెప్టెంబర్", "ta": "செப்டம்பர்", "ml": "സെപ്റ്റംബർ", "mr": "सप्टेंबर", "bn": "সেপ্টেম্বর", "gu": "સપ્ટેમ્બર"},
        10: {"en": "October", "hi": "अक्टूबर", "kn": "ಅಕ್ಟೋಬರ್", "te": "అక్టోబర్", "ta": "அக்டோபர்", "ml": "ഒക്ടോബർ", "mr": "ऑक्टोबर", "bn": "অক্টোবর", "gu": "ઓક્ટોબર"},
        11: {"en": "November", "hi": "नवंबर", "kn": "ನವೆಂಬರ್", "te": "నవంబర్", "ta": "நவம்பர்", "ml": "നവംബർ", "mr": "नोव्हेंबर", "bn": "নভেম্বর", "gu": "નવેમ્બર"},
        12: {"en": "December", "hi": "दिसंबर", "kn": "ಡಿಸೆಂಬರ್", "te": "డిసెంబర్", "ta": "டிசம்பர்", "ml": "ഡിസംബർ", "mr": "डिसेंबर", "bn": "ডিসেম্বর", "gu": "ડિસેમ્બર"}
    }

    # Soil type translations
    SOIL_TRANSLATIONS = {
        "clay": {"en": "Clay", "hi": "चिकनी मिट्टी", "kn": "ಜೇಡಿ ಮಣ್ಣು", "te": "బంకమట్టి నేల", "ta": "களிமண்", "ml": "കളിമണ്ണ്", "mr": "चिकणमाती", "bn": "এঁটেল মাটি", "gu": "ચીકણી માટી"},
        "sandy": {"en": "Sandy", "hi": "बलुई मिट्टी", "kn": "ಮರಳು ಮಣ್ಣು", "te": "ఇసుక నేల", "ta": "மணல் மண்", "ml": "മണൽ മണ്ണ്", "mr": "वालुकामय माती", "bn": "বেলে মাটি", "gu": "રેતાળ માટી"},
        "loamy": {"en": "Loamy", "hi": "दोमट मिट्टी", "kn": "ಮೆಕ್ಕಲು ಮಣ್ಣು", "te": "లోమీ నేల", "ta": "வண்டல் மண்", "ml": "ലോമി മണ്ണ്", "mr": "लोम माती", "bn": "দোআঁশ মাটি", "gu": "ગોરાડુ માટી"},
        "silty": {"en": "Silty", "hi": "गाद वाली मिट्टी", "kn": "ಹೂಳು ಮಣ್ಣು", "te": "ఒండ్రు నేల", "ta": "வண்டல் மண் (சில்தி)", "ml": "പലൽ മണ്ണ്", "mr": "गाळाची माती", "bn": "পলি মাটি", "gu": "કાંપવાળી માટી"}
    }

    # Water requirement translations
    WATER_TRANSLATIONS = {
        "high": {"en": "High", "hi": "अधिक", "kn": "ಹೆಚ್ಚು", "te": "ఎక్కువ", "ta": "அதிகம்", "ml": "കൂടുതൽ", "mr": "जास्त", "bn": "প্রচুর", "gu": "વધારે"},
        "medium": {"en": "Medium", "hi": "मध्यम", "kn": "ಮಧ್ಯಮ", "te": "మధ్యస్థం", "ta": "மிதமான", "ml": "മിതമായ", "mr": "मध्यम", "bn": "মাঝারি", "gu": "મધ્યમ"},
        "low": {"en": "Low", "hi": "कम", "kn": "ಕಡಿಮೆ", "te": "తక్కువ", "ta": "குறைந்த", "ml": "കുറഞ്ഞ", "mr": "कमी", "bn": "কম", "gu": "ઓછું"}
    }

    # Detail templates
    PHASE_1_TEXTS = {
        "en": "Prepare the land by tilling. Sow seeds at a depth of 2-3 cm with proper spacing. Ensure the soil is well moist.",
        "hi": "जुताई करके खेत तैयार करें। उचित दूरी पर 2-3 सेमी की गहराई पर बीज बोएं। सुनिश्चित करें कि मिट्टी अच्छी तरह से नम हो।",
        "kn": "ಉಳುಮೆ ಮಾಡಿ ನೆಲ ಸಿದ್ಧಪಡಿಸಿ. ಸೂಕ್ತ ಅಂತರದಲ್ಲಿ 2-3 ಸೆಂ.ಮೀ ಆಳದಲ್ಲಿ ಬಿತ್ತನೆ ಮಾಡಿ. ಮಣ್ಣಿನಲ್ಲಿ ಸಾಕಷ್ಟು ತೇವಾಂಶ ಇರುವುದನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
        "te": "దుక్కి దున్ని భూమిని సిద్ధం చేయండి. సరైన దూరంలో 2-3 సెం.మీ లోతులో విత్తనాలు నాటండి. నేల బాగా తేమగా ఉండేలా చూసుకోండి.",
        "ta": "உழுது நிலத்தைத் தயார் செய்யவும். தகுந்த இடைவெளியில் 2-3 செ.மீ ஆழத்தில் விதைகளை விதைக்கவும். மண் நன்றாக ஈரப்பதமாக இருப்பதை உறுதி செய்யவும்.",
        "ml": "നിലമുഴുത് പാകപ്പെടുത്തുക. കൃത്യമായ അകലത്തിൽ 2-3 സെ.മീ ആഴത്തിൽ വിത്തുകൾ നടുക. മണ്ണിൽ ആവശ്യത്തിന് ഈർപ്പം ഉണ്ടെന്ന് ഉറപ്പാക്കുക.",
        "mr": "नांगरणी करून जमीन तयार करा. योग्य अंतरावर २-३ सेमी खोलीवर बियाणे पेरा. माती ओलसर असावी याची खात्री करा.",
        "bn": "চাষ দিয়ে জমি প্রস্তুত করুন। সঠিক দূরত্ব বজায় রেখে ২-৩ সেমি গভীরে বীজ বপন করুন। মাটি যেন আর্দ্র থাকে তা নিশ্চিত করুন।",
        "gu": "ખેડ કરીને જમીન તૈયાર કરો. યોગ્ય અંતરે ૨-૩ સેમીની ઊંડાઈએ બીજ વાવો. જમીનમાં પૂરતો ભેજ હોવો જોઈએ."
    }

    PHASE_2_TEXTS = {
        "en": "Monitor seedling emergence. Conduct the first weeding after 20-25 days. Remove weak sprouts if crowding occurs.",
        "hi": "अंकुरण की निगरानी करें। 20-25 दिनों के बाद पहली निराई करें। जरूरत पड़ने पर कमजोर पौधों को हटा दें।",
        "kn": "ಮೊಳಕೆಯೊಡೆಯುವುದನ್ನು ಗಮನಿಸಿ. 20-25 ದಿನಗಳ ನಂತರ ಮೊದಲ ಕಳೆ ಕೀಳುವಿಕೆ ಮಾಡಿ. ಸಸಿಗಳು ದಟ್ಟವಾಗಿದ್ದರೆ ದುರ್ಬಲ ಸಸಿಗಳನ್ನು ತೆಗೆದುಹಾಕಿ.",
        "te": "మొలకల పెరుగుదలను గమనించండి. 20-25 రోజుల తర్వాత మొదటి కలుపు తీయండి. గుంపుగా ఉంటే బలహీనమైన మొలకలను తొలగించండి.",
        "ta": "முளைப்புத்திறனைக் கண்காணிக்கவும். 20-25 நாட்களுக்குப் பிறகு முதல் களை எடுக்கவும். அடர்த்தியாக இருந்தால் பலவீனமான செடிகளைக் களைந்து விடவும்.",
        "ml": "മുളപൊട്ടുന്നത് നിരീക്ഷിക്കുക. 20-25 ദിവസങ്ങൾക്ക് ശേഷം ആദ്യമായി കളകൾ നീക്കം ചെയ്യുക. കൂടുതൽ ഉള്ളയിടങ്ങളിൽ ബലഹീനമായവ നീക്കുക.",
        "mr": "रोपांच्या उगवणीवर लक्ष ठेवा. २०-२५ दिवसांनी पहिली खुरपणी करा. गर्दी झाल्यास कमकुवत रोपे काढून टाका.",
        "bn": "চারা গজানোর দিকে নজর রাখুন। ২০-২৫ দিন পর প্রথম নিড়ানি দিন। চারা ঘন হলে দুর্বল চারাগুলি তুলে ফেলুন।",
        "gu": "અંકુરણ પર ધ્યાન આપો. ૨૦-૨૫ દિવસ પછી પ્રથમ નિંદામણ કરો. વધારે ગીચતા હોય તો નબળા છોડ દૂર કરો."
    }

    PHASE_3_TEXTS = {
        "high": {
            "en": "Apply primary fertilizer dosage (NPK). Irrigate heavily; maintain standing water or high soil moisture.",
            "hi": "प्राथमिक उर्वरक (NPK) डालें। अधिक सिंचाई करें; खेत में पर्याप्त नमी या हल्का खड़ा पानी बनाए रखें।",
            "kn": "ಪ್ರಾಥಮಿಕ ಗೊಬ್ಬರ (NPK) ಹಾಕಿ. ಚೆನ್ನಾಗಿ ನೀರು ಹಾಯಿಸಿ; ಮಣ್ಣಿನಲ್ಲಿ ನಿರಂತರ ತೇವಾಂಶ ಇರಲಿ.",
            "te": "ప్రాథమిక ఎరువుల మోతాదును (NPK) వేయండి. బాగా నీరు పెట్టండి; పొలంలో నిరంతర తేమను కాపాడండి.",
            "ta": "ஆரம்ப கட்ட உரங்களை (NPK) இடவும். அதிக நீர்ப்பாசனம் செய்ய வேண்டும்; ஈரப்பதத்தை சீராக பராமரிக்கவும்.",
            "ml": "ആദ്യ ഗഡു വളം (NPK) പ്രയോഗിക്കുക. നന്നായി നനയ്ക്കുക; മണ്ണിൽ എപ്പോഴും നല്ല ഈർപ്പം ഉണ്ടായിരിക്കണം.",
            "mr": "पहिली खत मात्रा (NPK) द्या. भरपूर पाणी द्या; जमिनीत ओलावा किंवा हलके साचलेले पाणी ठेवा.",
            "bn": "প্রাথমিক সার (NPK) প্রয়োগ করুন। বেশি করে সেচ দিন; মাটিতে পর্যাপ্ত আর্দ্রতা বজায় রাখুন।",
            "gu": "પ્રાથમિક ખાતર (NPK) આપો. વધુ સિંચાઈ કરો; જમીનમાં સતત ભેજ જાળવી રાખો."
        },
        "medium": {
            "en": "Apply balanced NPK fertilizer. Irrigate every 6-8 days based on climate and rain.",
            "hi": "संतुलित NPK उर्वरक डालें। मौसम और बारिश के आधार पर हर 6-8 दिनों में सिंचाई करें।",
            "kn": "ಸಮತೋಲಿತ NPK ಗೊಬ್ಬರ ನೀಡಿ. ಹವಾಮಾನ ಮತ್ತು ಮಳೆಗೆ ಅನುಗುಣವಾಗಿ ಪ್ರತಿ 6-8 ದಿನಗಳಿಗೊಮ್ಮೆ ನೀರುಣಿಸಿ.",
            "te": "సమతుల్య NPK ఎరువులను వేయండి. వాతావరణం మరియు వర్షాన్ని బట్టి ప్రతి 6-8 రోజులకు నీరు పెట్టండి.",
            "ta": "சீரான NPK உரத்தை இடவும். காலநிலை மற்றும் மழையைப் பொறுத்து 6-8 நாட்களுக்கு ஒருமுறை நீர்ப்பாசனம் செய்யவும்.",
            "ml": "സമീകൃത വളം (NPK) നൽകുക. കാലാവസ്ഥയും മഴയും കണക്കിലെടുത്ത് 6-8 ദിവസത്തിലൊരിക്കൽ നനയ്ക്കുക.",
            "mr": "संतुलित NPK खत द्या. हवामान आणि पाऊस पाहून दर ६-८ दिवसांनी पाणी द्या.",
            "bn": "সুষম NPK সার দিন। আবহাওয়া ও বৃষ্টির ওপর ভিত্তি করে প্রতি ৬-৮ দিন অন্তর সেচ দিন।",
            "gu": "સંતુલિત NPK ખાતર આપો. હવામાન અને વરસાદના આધારે દર ૬-૮ દિવસે સિંચાઈ કરો."
        },
        "low": {
            "en": "Apply organic compost or light nitrogen. Irrigate sparingly, only if the soil is completely dry.",
            "hi": "जैविक खाद या हल्की नाइट्रोजन डालें। बहुत कम सिंचाई करें, केवल तभी जब मिट्टी पूरी तरह सूख जाए।",
            "kn": "ಸಾವಯವ ಕಂಪೋಸ್ಟ್ ಅಥವಾ ಕಡಿಮೆ ಪ್ರಮಾಣದ ಸಾರಜನಕ ಹಾಕಿ. ಮಣ್ಣು ಸಂಪೂರ್ಣ ಒಣಗಿದಾಗ ಮಾತ್ರ ಹಗುರವಾಗಿ ನೀರು ನೀಡಿ.",
            "te": "సేంద్రీయ ఎరువు లేదా తేలికపాటి నత్రజని వేయండి. నేల పూర్తిగా ఎండిపోయినప్పుడు మాత్రమే తక్కువగా నీరు పెట్టండి.",
            "ta": "கரிம உரம் அல்லது லேசான நைட்ரஜன் இடவும். மண் முழுமையாக காய்ந்தால் மட்டுமே குறைந்த அளவில் நீர் பாய்ச்சவும்.",
            "ml": "ജൈവവളമോ കുറഞ്ഞ അളവിൽ നൈട്രജനോ നൽകുക. മണ്ണ് പൂർണ്ണമായും ഉണങ്ങുമ്പോൾ മാത്രം ആവശ്യത്തിന് നനയ്ക്കുക.",
            "mr": "सेंद्रिय खत किंवा हलके नायट्रोजन द्या. पाणी कमी द्या, केवळ जमीन पूर्ण सुकल्यास सिंचन करावे.",
            "bn": "জৈব সার বা হালকা নাইট্রোজেন দিন। খুব কম সেচ দিন, কেবল যখন মাটি সম্পূর্ণ শুকিয়ে যাবে।",
            "gu": "સેન્દ્રીય ખાતર અથવા હળવું નાઇટ્રોજન આપો. ખૂબ ઓછી સિંચાઈ કરો, માત્ર જમીન સુકાય ત્યારે જ."
        }
    }

    PHASE_4_TEXTS = {
        "en": "Perform regular insect inspection. In case of attacks, use neem oil or organic spray. Apply secondary fertilizer.",
        "hi": "नियमित कीट निरीक्षण करें। प्रकोप होने पर नीम का तेल या जैविक कीटनाशक छिड़कें। दूसरा उर्वरक दें।",
        "kn": "ನಿಯಮಿತವಾಗಿ ಕೀಟಗಳ ತಪಾಸಣೆ ಮಾಡಿ. ಕೀಟ ಬಾಧೆಯಿದ್ದರೆ ಸಾಬೂನು ನೀರು ಅಥವಾ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸಿ. ಎರಡನೇ ಗೊಬ್ಬರ ನೀಡಿ.",
        "te": "క్రమం తప్పకుండా పురుగుల తనిఖీ చేయండి. ఆశించినట్లయితే వేప నూనె లేదా సేంద్రీय మందులు పిచికారీ చేయండి. రెండవ విడత ఎరువు వేయండి.",
        "ta": "பூச்சி தாக்குதலை தொடர்ந்து கண்காணிக்கவும். தேவைப்படின் வேப்பெண்ணெய் அல்லது கரிம பூச்சிக்கொல்லி தெளிக்கவும். இரண்டாம் கட்ட உரமிடவும்.",
        "ml": "കീടങ്ങൾ ഉണ്ടോ എന്ന് പരിശോധിക്കുക. ആക്രമണമുണ്ടായാൽ വേപ്പെണ്ണയോ ജൈവ കീടനാശിനിയോ തളിക്കുക. രണ്ടാം തവണ വളം നൽകുക.",
        "mr": "नियमित कीड पाहणी करा. प्रादुर्भाव झाल्यास निंबोळी अर्क किंवा सेंद्रिय औषध फवारा. खताचा दुसरा हप्ता द्या.",
        "bn": "নিয়মিত পোকা পরিদর্শন করুন। আক্রমণ হলে নিম তেল বা জৈব কীটনাশক স্প্রে করুন। দ্বিতীয় কিস্তির সার দিন।",
        "gu": "નિયમિત જીવાતનું નિરીક્ષણ કરો. ઉપદ્રવ જણાય તો લીમડાનું તેલ અથવા સેન્દ્રીય દવા છાંટો. બીજું ખાતર આપો."
    }

    PHASE_5_TEXTS = {
        "en": "Look for maturity signs (leaves yellowing or grains drying). Harvest carefully, dry in shade, and store in a dry place.",
        "hi": "परिपक्वता के संकेत (पत्तियों का पीला होना या दाने सूखना) देखें। सावधानी से कटाई करें, छाया में सुखाएं और सूखे स्थान पर स्टोर करें।",
        "kn": "ಬೆಳೆ ಪಕ್ವವಾಗುವ ಲಕ್ಷಣಗಳನ್ನು ಗಮನಿಸಿ (ಎಲೆಗಳು ಹಳದಿಯಾಗುವುದು ಅಥವಾ ಧಾನ್ಯ ಒಣಗುವುದು). ಎಚ್ಚರಿಕೆಯಿಂದ ಕಟಾವು ಮಾಡಿ, ನೆರಳಿನಲ್ಲಿ ಒಣಗಿಸಿ ಒಣ ಜಾಗದಲ್ಲಿ ಶೇಖರಿಸಿ.",
        "te": "పంట పక్వానికి వచ్చిన గుర్తులను (ఆకులు పసుపు రంగులోకి మారడం లేదా గింజలు ఎండడం) గమనించండి. జాగ్రత్తగా కోసి, నీడలో ఎండబెట్టి పొడి ప్రదేశంలో నిల్వ చేయండి.",
        "ta": "அறுவடைக்கு தயாரான அறிகுறிகளைக் கவனிக்கவும் (இலைகள் மஞ்சளாவது அல்லது தானியங்கள் காய்வது). கவனமாக அறுவடை செய்து, நிழலில் உலர்த்தி உலர் இடத்தில் சேமிக்கவும்.",
        "ml": "വിളഞ്ഞ ലക്ഷണങ്ങൾ നോക്കുക (ഇലകൾ മഞ്ഞനിറമാകുകയോ കായ് ഉണങ്ങുകയോ ചെയ്യുക). ശ്രദ്ധയോടെ വിളവെടുക്കുക, തണലിൽ ഉണക്കി സൂക്ഷിക്കുക.",
        "mr": "पीक पक्व झाल्याची चिन्हे (पाने पिवळी पडणे किंवा दाणे वाळणे) तपासा. काळजीपूर्वक कापणी करा, सावलीत वाळवून कोरड्या जागेत साठवा.",
        "bn": "পরিপক্বতার লক্ষণ (পাতা হলুদ হওয়া বা দানা শুকানো) খেয়াল করুন। সাবধানে ফসল কাটুন, ছায়ায় শুকান এবং শুকনো জায়গায় সংরক্ষণ করুন।",
        "gu": "પાક પાકવાની નિશાનીઓ (પાંદડા પીળા પડવા કે દાણા સુકાવા) જુઓ. સાવચેતીપૂર્વક લણણી કરો, છાંયડામાં સૂકવો અને સૂકી જગ્યાએ સંગ્રહ કરો."
    }

    def __init__(self):
        self.crop_database = self._load_crop_database()

    def _load_crop_database(self) -> Dict[str, Any]:
        data_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "expert_data",
            "crop_database.json"
        )
        try:
            with open(data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading crop database: {str(e)}")
            return {"crops": []}

    def get_season_by_month(self, month: int) -> str:
        if month in [6, 7, 8, 9, 10]:
            return "kharif"
        elif month in [11, 12, 1, 2, 3]:
            return "rabi"
        else:
            return "zaid"

    def calculate_suitability(self, crop: Dict[str, Any], month: int, soil_type: str, ph: float, water_source: str, budget: str = "medium") -> Dict[str, Any]:
        score = 0
        reasons = []
        warnings = []

        # 1. Season Match (Max 40 points)
        target_season = self.get_season_by_month(month)
        if crop["season"] == target_season:
            score += 40
            reasons.append({"en": "Perfect seasonal alignment.", "hi": "सटीक मौसमी अनुकूलता।", "kn": "ಪರಿಪೂರ್ಣ ಕಾಲೋಚಿತ ಹೊಂದಾಣಿಕೆ."})
        else:
            warnings.append({"en": "Outside ideal growing season.", "hi": "आदर्श बढ़ते मौसम से बाहर।", "kn": "ಆದರ್ಶ ಬೆಳವಣಿಗೆಯ ಋತುವಿನ ಹೊರಗಿದೆ."})

        # 2. Soil Type Match (Max 20 points)
        if soil_type.lower() in [s.lower() for s in crop["soil_types"]]:
            score += 20
            reasons.append({"en": "Soil type is highly suitable.", "hi": "मिट्टी का प्रकार अत्यधिक उपयुक्त है।", "kn": "ಮಣ್ಣಿನ ಪ್ರಕಾರವು ಅತ್ಯಂತ ಸೂಕ್ತವಾಗಿದೆ."})
        else:
            score += 5
            warnings.append({"en": "Soil type is sub-optimal.", "hi": "मिट्टी का प्रकार कम अनुकूल है।", "kn": "ಮಣ್ಣಿನ ಪ್ರಕಾರವು ಅಷ್ಟೊಂದು ಸೂಕ್ತವಲ್ಲ."})

        # 3. pH Match (Max 20 points)
        min_ph = crop["min_ph"]
        max_ph = crop["max_ph"]
        if min_ph <= ph <= max_ph:
            score += 20
            reasons.append({"en": f"Soil pH ({ph}) is in the ideal range ({min_ph}-{max_ph}).", 
                            "hi": f"मिट्टी का पीएच ({ph}) आदर्श सीमा ({min_ph}-{max_ph}) में है।",
                            "kn": f"ಮಣ್ಣಿನ pH ({ph}) ಆದರ್ಶ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ ({min_ph}-{max_ph})."})
        elif (min_ph - 0.5) <= ph <= (max_ph + 0.5):
            score += 10
            warnings.append({"en": f"Soil pH ({ph}) is acceptable but slightly off the ideal range ({min_ph}-{max_ph}).",
                             "hi": f"मिट्टी का पीएच ({ph}) स्वीकार्य है लेकिन आदर्श सीमा से थोड़ा बाहर है।",
                             "kn": f"ಮಣ್ಣಿನ pH ({ph}) ಸ್ವೀಕಾರಾರ್ಹ ಆದರೆ ಆದರ್ಶ ವ್ಯಾಪ್ತಿಯಿಂದ ಸ್ವಲ್ಪ ಹೊರಗಿದೆ."})
        else:
            warnings.append({"en": f"Soil pH ({ph}) is unfavorable. Ideal is {min_ph}-{max_ph}.",
                             "hi": f"मिट्टी का पीएच ({ph}) प्रतिकूल है। आदर्श {min_ph}-{max_ph} है।",
                             "kn": f"ಮಣ್ಣಿನ pH ({ph}) ಪ್ರತಿಕೂಲವಾಗಿದೆ. ಆದರ್ಶ pH {min_ph}-{max_ph} ಆಗಿದೆ."})

        # 4. Water Availability/Source Match (Max 20 points)
        # Borewell, Canal, Rainfed, Drip
        water_req = crop["water_requirement"]
        if water_req == "high":
            if water_source.lower() in ["canal", "borewell"]:
                score += 20
                reasons.append({"en": "Sufficient water supply available for high-water crop.", "hi": "उच्च-पानी की फसल के लिए पर्याप्त जल आपूर्ति उपलब्ध है।", "kn": "ಹೆಚ್ಚಿನ ನೀರಿನ ಬೆಳೆಗೆ ಸಾಕಷ್ಟು ನೀರು ಲಭ್ಯವಿದೆ."})
            elif water_source.lower() == "drip":
                score += 10
                warnings.append({"en": "Drip irrigation might be insufficient for this crop.", "hi": "इस फसल के लिए ड्रिप सिंचाई अपर्याप्त हो सकती है।", "kn": "ಈ ಬೆಳೆಗೆ ಹನಿ ನೀರಾವರಿ ಸಾಕಾಗದೇ ಇರಬಹುದು."})
            else:
                warnings.append({"en": "Rainfed farming is highly risky for high-water crops.", "hi": "ज्यादा पानी वाली फसलों के लिए वर्षा आधारित खेती अत्यधिक जोखिम भरी है।", "kn": "ಹೆಚ್ಚಿನ ನೀರಿನ ಬೆಳೆಗಳಿಗೆ ಮಳೆಯಾಶ್ರಿತ ಕೃಷಿ ಅತ್ಯಂತ ಅಪಾಯಕಾರಿ."})
        elif water_req == "medium":
            if water_source.lower() in ["canal", "borewell", "drip"]:
                score += 20
                reasons.append({"en": "Water source matches moderate irrigation needs.", "hi": "जल स्रोत मध्यम सिंचाई आवश्यकताओं के अनुकूल है।", "kn": "ನೀರಿನ ಮೂಲವು ಮಧ್ಯಮ ನೀರಾವರಿ ಅಗತ್ಯಗಳಿಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತದೆ."})
            else:
                score += 10
                warnings.append({"en": "Rainfed supply might lead to stress during dry spells.", "hi": "वर्षा आधारित आपूर्ति सूखे दौर में तनाव पैदा कर सकती है।", "kn": "ಮಳೆಯಾಶ್ರಿತ ನೀರು ಒಣ ಹವೆ ಇದ್ದಾಗ ಕೊರತೆಯಾಗಬಹುದು."})
        else: # low water req
            if water_source.lower() in ["drip", "rainfed"]:
                score += 20
                reasons.append({"en": "Excellent match! Water conserving source matches low-water crop.", "hi": "शानदार मेल! पानी बचाने वाला स्रोत कम पानी की फसल के अनुकूल है।", "kn": "ಅತ್ಯುತ್ತಮ ಹೊಂದಾಣಿಕೆ! ಕಡಿಮೆ ನೀರಿನ ಬೆಳೆಗೆ ಸೂಕ್ತ ಮೂಲ."})
            else:
                score += 15
                reasons.append({"en": "Water source is sufficient but monitor to avoid overwatering.", "hi": "जल स्रोत पर्याप्त है लेकिन जलभराव से बचने के लिए निगरानी रखें।", "kn": "ನೀರಿನ ಮೂಲ ಸಾಕಷ್ಟಿದೆ ಆದರೆ ಅತಿಯಾದ ನೀರುಣಿಸುವುದನ್ನು ತಪ್ಪಿಸಲು ಗಮನಿಸಿ."})

        # 5. Budget Fit (Max 10 points)
        crop_budget = crop.get("budget", "medium")
        if budget == "low":
            if crop_budget == "low":
                score += 10
                reasons.append({"en": "Affordable option for low-budget farmers.", "hi": "कम बजट वाले किसानों के लिए किफायती विकल्प।", "kn": "ಕಡಿಮೆ ಬಜೆಟ್ ಕೃಷಿಕರಿಗೆ ಕೈಗೆಟುಕುವ ಆಯ್ಕೆಯಾಗಿದೆ."})
            elif crop_budget == "medium":
                score += 6
                warnings.append({"en": "Moderate cost crop; review profit margin before planting.", "hi": "मध्यम लागत वाली फसल; बोने से पहले लाभ मार्जिन की जांच करें।", "kn": "ಮಧ್ಯಮ ವೆಚ್ಚದ ಬೆಳೆ; ಬಿತ್ತುವ ಮೊದಲು ಲಾಭದ ಅಂಚನ್ನು ಪರಿಶೀಲಿಸಿ."})
            else:
                warnings.append({"en": "High input cost may be too risky for a low-budget plan.", "hi": "उच्च निवेश लागत कम बजट योजना के लिए बहुत जोखिम भरी हो सकती है।", "kn": "ಕಡಿಮೆ ಬಜೆಟ್ ಯೋಜನೆಗೆ ಹೆಚ್ಚಿನ ಪರಿಚಲನಾ ವೆಚ್ಚ ಅಪಾಯಕಾರಿ ಆಗಬಹುದು."})
        elif budget == "high":
            if crop_budget == "high":
                score += 10
                reasons.append({"en": "High-investment crop fits an ambitious premium plan.", "hi": "उच्च निवेश वाली फसल एक महत्वाकांक्षी प्रीमियम योजना के लिए उपयुक्त है।", "kn": "ಹೆಚ್ಚಿನ ಹೂಡಿಕೆಯ ಬೆಳೆ ಭವಿಷ್ಯ ориентಿತ ಯೋಜನೆಗೆ ಸೂಕ್ತವಾಗಿದೆ."})
            elif crop_budget == "medium":
                score += 6
                reasons.append({"en": "Balanced investment option for a premium farm setup.", "hi": "प्रीमियम खेत व्यवस्था के लिए संतुलित निवेश विकल्प।", "kn": "ಪ್ರೀಮಿಯಂ ಕೃಷಿ ಸೆಟಪ್‌ಗೆ ಸಮತೋಲಿತ ಹೂಡಿಕೆಯ ಆಯ್ಕೆ."})
            else:
                warnings.append({"en": "Low-cost crop may not fully exploit a high-budget plan.", "hi": "कम लागत वाली फसल उच्च बजट योजना का पूरा फायदा नहीं उठा सकती।", "kn": "ಕಡಿಮೆ ವೆಚ್ಚದ ಬೆಳೆ ಹೆಚ್ಚಿನ ಬಜೆಟ್ ಯೋಜನೆಯನ್ನು ಸಂಪೂರ್ಣವಾಗಿ ಬಳಸುವುದಿಲ್ಲ."})
        else:
            if crop_budget == budget:
                score += 8
                reasons.append({"en": "Budget requirement is a reasonable match.", "hi": "बजट आवश्यकता उचित मेल है।", "kn": "ಬಜೆಟ್ ಅಗತ್ಯತೆ ಸೂಕ್ತ ಹೊಂದಾಣಿಕೆ ಆಗಿದೆ."})
            else:
                score += 4
                warnings.append({"en": "Budget may need a small adjustment for this crop.", "hi": "इस फसल के लिए बजट में थोड़ा समायोजन की आवश्यकता हो सकती है।", "kn": "ಈ ಬೆಳೆಗೆ ಬಜೆಟ್‌ನಲ್ಲಿ ಸಣ್ಣ ಸರಿಹೊಂದಿಕೆ ಬೇಕಾಗಬಹುದು."})

        score = max(0, min(score, 100))

        return {
            "score": score,
            "reasons": reasons,
            "warnings": warnings
        }

    def generate_calendar(self, crop: Dict[str, Any], start_month: int, lang: str) -> List[Dict[str, Any]]:
        calendar_steps = []
        duration = crop["duration_months"]
        water_req = crop["water_requirement"]

        # Spread the 5 phases across the growth duration
        # If duration is 3 months: Phase 1: Month 1, Phase 2-3: Month 2, Phase 4-5: Month 3
        # If duration is 4 months: Phase 1: Month 1, Phase 2: Month 2, Phase 3: Month 3, Phase 4-5: Month 4
        # If duration is 5 months: 1 phase per month
        # If duration is 12 months (sugarcane): scale appropriately
        
        phase_months = []
        if duration <= 3:
            phase_months = [1, 2, 2, 3, 3]
        elif duration == 4:
            phase_months = [1, 2, 3, 4, 4]
        elif duration == 5:
            phase_months = [1, 2, 3, 4, 5]
        elif duration == 6:
            phase_months = [1, 2, 3, 5, 6]
        else: # Long term like sugarcane (12 months)
            phase_months = [1, 3, 6, 9, 12]

        current_month = start_month
        for idx in range(1, 6):
            step_month_offset = phase_months[idx - 1]
            actual_month_num = ((start_month - 1 + step_month_offset - 1) % 12) + 1
            
            month_name = self.MONTH_NAMES[actual_month_num].get(lang, self.MONTH_NAMES[actual_month_num]["en"])
            phase_title = self.PHASE_TITLES[idx].get(lang, self.PHASE_TITLES[idx]["en"])

            # Determine detail text based on phase
            if idx == 1:
                detail = self.PHASE_1_TEXTS.get(lang, self.PHASE_1_TEXTS["en"])
            elif idx == 2:
                detail = self.PHASE_2_TEXTS.get(lang, self.PHASE_2_TEXTS["en"])
            elif idx == 3:
                detail = self.PHASE_3_TEXTS[water_req].get(lang, self.PHASE_3_TEXTS[water_req]["en"])
            elif idx == 4:
                detail = self.PHASE_4_TEXTS.get(lang, self.PHASE_4_TEXTS["en"])
            else:
                detail = self.PHASE_5_TEXTS.get(lang, self.PHASE_5_TEXTS["en"])

            calendar_steps.append({
                "phase": idx,
                "month_num": actual_month_num,
                "month_name": month_name,
                "title": phase_title,
                "detail": detail.replace("[CROP_NAME]", crop["name"].get(lang, crop["name"]["en"]))
            })

        return calendar_steps

    def get_recommendations(self, month: int, soil_type: str, ph: float, water_source: str, lang: str = "en", budget: str = "medium", additional_info: str = "") -> Dict[str, Any]:
        results = []
        
        for crop in self.crop_database.get("crops", []):
            suitability = self.calculate_suitability(crop, month, soil_type, ph, water_source, budget=budget)
            
            # Map reasons and warnings to requested language
            localized_reasons = []
            for r in suitability["reasons"]:
                localized_reasons.append(r.get(lang, r["en"]))
                
            localized_warnings = []
            for w in suitability["warnings"]:
                localized_warnings.append(w.get(lang, w["en"]))

            # Generate crop calendar
            calendar = self.generate_calendar(crop, month, lang)

            localized_soil_types = [self.SOIL_TRANSLATIONS[s].get(lang, self.SOIL_TRANSLATIONS[s]["en"]) for s in crop["soil_types"]]
            localized_water = self.WATER_TRANSLATIONS[crop["water_requirement"]].get(lang, self.WATER_TRANSLATIONS[crop["water_requirement"]]["en"])

            results.append({
                "id": crop["id"],
                "name": crop["name"].get(lang, crop["name"]["en"]),
                "season": crop["season"],
                "soil_types": localized_soil_types,
                "min_ph": crop["min_ph"],
                "max_ph": crop["max_ph"],
                "water_requirement": localized_water,
                "duration_months": crop["duration_months"],
                "difficulty": crop["difficulty"],
                "description": crop["description"].get(lang, crop["description"]["en"]),
                "score": suitability["score"],
                "reasons": localized_reasons,
                "warnings": localized_warnings,
                "calendar": calendar
            })

        # Sort by score descending
        results.sort(key=lambda x: x["score"], reverse=True)

        # Localize soil, water labels
        translated_inputs = {
            "soil_type": self.SOIL_TRANSLATIONS.get(soil_type, {}).get(lang, soil_type),
            "water_source": water_source.capitalize(),
            "ph": ph,
            "month": self.MONTH_NAMES[month].get(lang, self.MONTH_NAMES[month]["en"]),
            "budget": budget,
            "additional_info": additional_info,
        }

        return {
            "success": True,
            "inputs": translated_inputs,
            "recommendations": results
        }
