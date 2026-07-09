import { useState, useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { translations } from "../utils/translations";

export default function Advisory() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  // Read URL lang parameter, fallback to 'en'
  const langParam = searchParams.get("lang") || "en";
  const [lang, setLang] = useState(translations[langParam] ? langParam : "en");

  // Keep state and URL search params in sync
  useEffect(() => {
    if (translations[langParam]) {
      setLang(langParam);
    }
  }, [langParam]);

  const t = translations[lang];

  // Form states
  const [location, setLocation] = useState("");
  const [month, setMonth] = useState("");
  const [crops, setCrops] = useState("");
  const [soilType, setSoilType] = useState("loamy");
  const [ph, setPh] = useState("6.5");
  const [waterSource, setWaterSource] = useState("canal");
  const [budget, setBudget] = useState("medium");
  const [additionalInfo, setAdditionalInfo] = useState("");

  const handleLangChange = (newLang) => {
    setLang(newLang);
    setSearchParams({ lang: newLang });
  };

  const handleSubmit = (e) => {
    e.preventDefault();

    if (!location.trim()) {
      alert(lang === "hi" ? "कृपया अपना स्थान दर्ज करें" : "Please enter your location");
      return;
    }

    if (!month) {
      alert(lang === "hi" ? "कृपया बोने का महीना चुनें" : "Please select a sowing month");
      return;
    }

    // Default crop input to all crops if left blank
    const cropList = crops.trim() 
      ? crops.split(",").map(c => c.trim()).filter(Boolean)
      : ["Rice", "Wheat", "Maize", "Cotton", "Soybean", "Groundnut", "Sugarcane", "Jowar", "Bajra", "Barley", "Mustard", "Gram", "Peas", "Lentil", "Potato", "Onion", "Watermelon", "Muskmelon", "Cucumber", "Bitter Gourd", "Pumpkin", "Moong Dal"];

    navigate(`/expertrecommendations/result?lang=${lang}`, {
      state: {
        location: location.trim(),
        month: Number(month),
        crops: cropList,
        soil_type: soilType,
        ph: parseFloat(ph) || 6.5,
        water_source: waterSource,
        budget: budget,
        additional_info: additionalInfo.trim(),
        lang,
      },
    });
  };

  const infoLabel = lang === "hi" ? "अतिरिक्त जानकारी" : lang === "kn" ? "ಹೆಚ್ಚಿನ ಮಾಹಿತಿ" : lang === "te" ? "అదనపు సమాచారం" : lang === "ta" ? "கூடுதல் தகவல்" : lang === "ml" ? "അധിക വിവരങ്ങൾ" : lang === "mr" ? "अतिरिक्त माहिती" : lang === "bn" ? "অতিরিক্ত তথ্য" : lang === "gu" ? "વધારાની માહિતી" : "Additional Information";
  const infoPlaceholder = lang === "hi" ? "उदाहरण: छोटा खेत, कम बजट, जल्दी कटाई" : lang === "kn" ? "ಉದಾಹರಣೆ: ಸಣ್ಣ ತೋಟ, ಕಡಿಮೆ ಬಜೆಟ್, ಬೇಗನೆ ಕಟಾವು" : lang === "te" ? "ఉదాహరణ: చిన్న పొలం, తక్కువ బడ్జెట్, త్వరగా కోత" : lang === "ta" ? "எடுத்துக்காட்டு: சிறிய பண்ணை, குறைந்த பட்ஜெட், விரைவான அறுவடை" : lang === "ml" ? "ഉദാഹരണം: ചെറിയ مزം, കുറഞ്ഞ ബജറ്റ്, വേഗത്തിൽ വിളവെടുക്കൽ" : lang === "mr" ? "उदाहरण: लहान शेत, कमी बजेट, लवकर कापणी" : lang === "bn" ? "উদাহরণ: ছোট খামার, কম বাজেট, দ্রুত ফসল কাটার সময়" : lang === "gu" ? "ઉદાહરણ: નાનું ખેતર, ઓછું બજેટ, ઝડપી લણણી" : "Example: small plot, tight budget, quick harvest";

  return (
    <div className="app-container">
      <div className="btn-print-hide" style={{ marginBottom: "20px" }}>
        <button className="btn-secondary" onClick={() => navigate(`/expertrecommendations?lang=${lang}`)}>
          ← {t.backBtn}
        </button>
      </div>
      <div className="premium-card">
        <h1 className="main-title">{t.formHeading}</h1>
        
        {/* Language Pill Selector */}
        <div className="form-group" style={{ marginBottom: "28px" }}>
          <label className="form-label">{t.languageLabel}</label>
          <div className="lang-selector-row">
            <button className={`lang-pill-btn ${lang === "en" ? "active" : ""}`} onClick={() => handleLangChange("en")}>English</button>
            <button className={`lang-pill-btn ${lang === "hi" ? "active" : ""}`} onClick={() => handleLangChange("hi")}>हिंदी (Hindi)</button>
            <button className={`lang-pill-btn ${lang === "kn" ? "active" : ""}`} onClick={() => handleLangChange("kn")}>ಕನ್ನಡ (Kannada)</button>
            <button className={`lang-pill-btn ${lang === "te" ? "active" : ""}`} onClick={() => handleLangChange("te")}>తెలుగు (Telugu)</button>
            <button className={`lang-pill-btn ${lang === "ta" ? "active" : ""}`} onClick={() => handleLangChange("ta")}>தமிழ் (Tamil)</button>
            <button className={`lang-pill-btn ${lang === "ml" ? "active" : ""}`} onClick={() => handleLangChange("ml")}>മലയാളം (Malayalam)</button>
            <button className={`lang-pill-btn ${lang === "mr" ? "active" : ""}`} onClick={() => handleLangChange("mr")}>मराठी (Marathi)</button>
            <button className={`lang-pill-btn ${lang === "bn" ? "active" : ""}`} onClick={() => handleLangChange("bn")}>বাংলা (Bengali)</button>
            <button className={`lang-pill-btn ${lang === "gu" ? "active" : ""}`} onClick={() => handleLangChange("gu")}>ગુજરાતી (Gujarati)</button>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            
            {/* Location */}
            <div className="form-group">
              <label className="form-label">{t.locationLabel}</label>
              <input
                className="form-input"
                type="text"
                value={location}
                onChange={e => setLocation(e.target.value)}
                placeholder={t.locationPlaceholder}
                required
              />
            </div>

            {/* Month */}
            <div className="form-group">
              <label className="form-label">{t.monthLabel}</label>
              <select
                className="form-select"
                value={month}
                onChange={e => setMonth(e.target.value)}
                required
              >
                <option value="">{t.monthPlaceholder}</option>
                {t.monthsList.map((m, idx) => idx > 0 && (
                  <option key={idx} value={idx}>{m}</option>
                ))}
              </select>
            </div>

            {/* Soil Type */}
            <div className="form-group">
              <label className="form-label">{t.soilTypeLabel}</label>
              <select
                className="form-select"
                value={soilType}
                onChange={e => setSoilType(e.target.value)}
              >
                <option value="loamy">{t.soilTypes.loamy}</option>
                <option value="clay">{t.soilTypes.clay}</option>
                <option value="sandy">{t.soilTypes.sandy}</option>
                <option value="silty">{t.soilTypes.silty}</option>
              </select>
            </div>

            {/* Soil pH */}
            <div className="form-group">
              <label className="form-label">{t.phLabel}</label>
              <input
                className="form-input"
                type="number"
                step="0.1"
                min="0"
                max="14"
                value={ph}
                onChange={e => setPh(e.target.value)}
                placeholder={t.phPlaceholder}
              />
            </div>

            {/* Irrigation Source */}
            <div className="form-group">
              <label className="form-label">{t.waterSourceLabel}</label>
              <select
                className="form-select"
                value={waterSource}
                onChange={e => setWaterSource(e.target.value)}
              >
                <option value="canal">{t.waterSources.canal}</option>
                <option value="borewell">{t.waterSources.borewell}</option>
                <option value="drip">{t.waterSources.drip}</option>
                <option value="rainfed">{t.waterSources.rainfed}</option>
              </select>
            </div>

            {/* Budget / Farming Scale */}
            <div className="form-group">
              <label className="form-label">{t.budgetLabel}</label>
              <select
                className="form-select"
                value={budget}
                onChange={e => setBudget(e.target.value)}
              >
                <option value="medium">{t.budgetPrefs.medium}</option>
                <option value="low">{t.budgetPrefs.low}</option>
                <option value="high">{t.budgetPrefs.high}</option>
              </select>
            </div>

          </div>

          {/* Crops interested */}
          <div className="form-group" style={{ marginBottom: "20px" }}>
            <label className="form-label">{t.cropsLabel}</label>
            <input
              className="form-input"
              type="text"
              value={crops}
              onChange={e => setCrops(e.target.value)}
              placeholder={t.cropsPlaceholder}
            />
          </div>

          <div className="form-group" style={{ marginBottom: "32px" }}>
            <label className="form-label">{infoLabel}</label>
            <textarea
              className="form-input"
              rows="3"
              value={additionalInfo}
              onChange={e => setAdditionalInfo(e.target.value)}
              placeholder={infoPlaceholder}
            />
          </div>

          <button className="btn-primary" type="submit">
            ✨ {t.submitBtn}
          </button>
        </form>
      </div>
    </div>
  );
}
