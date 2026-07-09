import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import useExpertAdvice from "../hooks/useExpertAdvice";
import { sendSMS } from "../api/expertApi";
import { translations } from "../utils/translations";

function CircularProgress({ score }) {
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="circular-meter">
      <svg viewBox="0 0 100 100" className="circular-chart">
        <circle cx="50" cy="50" r={radius} className="circular-bg" />
        <circle
          cx="50"
          cy="50"
          r={radius}
          className="circular-progress"
          style={{ strokeDasharray: circumference, strokeDashoffset: offset }}
        />
      </svg>
      <div className="circular-label">
        <span>{score}</span>
        <small>%</small>
      </div>
    </div>
  );
}

export default function Result() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const [searchParams] = useSearchParams();
  const { data, loading, error, fetchAdvice } = useExpertAdvice();

  // Read URL lang parameter, fallback to state lang or 'en'
  const langParam = searchParams.get("lang") || state?.lang || "en";
  const lang = translations[langParam] ? langParam : "en";
  const t = translations[lang];

  const [selectedCropId, setSelectedCropId] = useState("");
  const [phone, setPhone] = useState("");
  const [smsStatus, setSmsStatus] = useState("");

  useEffect(() => {
    if (state) {
      fetchAdvice(state);
    } else {
      // If no state, go back
      navigate(`/expertrecommendations/advisory?lang=${lang}`);
    }
  }, [state]);

  // Set default selected crop once recommendations load
  useEffect(() => {
    if (data?.recommendations?.recommendations?.length > 0) {
      setSelectedCropId(data.recommendations.recommendations[0].id);
    }
  }, [data]);

  if (loading) {
    return (
      <div className="app-container" style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: "80vh" }}>
        <div className="premium-card" style={{ textAlign: "center" }}>
          <div className="home-logo-box animate-pulse">🌾</div>
          <p style={{ color: "var(--primary-medium)", fontWeight: "bold", fontSize: "1.2rem" }}>
            {t.loadingText}
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="app-container" style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: "80vh" }}>
        <div className="premium-card" style={{ textAlign: "center", borderColor: "var(--danger)" }}>
          <div className="home-logo-box">❌</div>
          <p style={{ color: "var(--danger)", fontWeight: "bold", fontSize: "1.25rem", marginBottom: "20px" }}>{error}</p>
          <button className="btn-secondary" onClick={() => navigate(`/expertrecommendations/advisory?lang=${lang}`)}>{t.backBtn}</button>
        </div>
      </div>
    );
  }

  const w = data?.weather?.weather || data?.weather;
  const recommendations = data?.recommendations?.recommendations || [];
  const selectedCrop = recommendations.find(c => c.id === selectedCropId);
  const priceData = data?.prices;

  // Print function
  const handlePrint = () => {
    window.print();
  };

  // SMS sender function
  const handleSendSMS = async () => {
    if (!phone.trim()) {
      alert(lang === "hi" ? "कृपया फोन नंबर दर्ज करें" : "Please enter phone number");
      return;
    }

    if (!selectedCrop) return;

    let message = `🌾 Krishi Mitra Crop Advisory 🌾\n`;
    message += `Crop: ${selectedCrop.name} (${selectedCrop.score}% Match)\n`;
    message += `Soil Type: ${data.recommendations?.inputs?.soil_type || ""}\n`;
    message += `Ideal pH: ${selectedCrop.min_ph}-${selectedCrop.max_ph}\n`;
    message += `Water Requirement: ${selectedCrop.water_requirement}\n\n`;
    
    message += `📅 Cultivation Steps:\n`;
    selectedCrop.calendar.forEach(step => {
      message += `• ${step.month_name} (${step.title}): ${step.detail.substring(0, 50)}...\n`;
    });

    try {
      setSmsStatus("Sending...");
      await sendSMS(phone.trim(), message);
      setSmsStatus(t.smsSuccess);
    } catch (err) {
      console.error(err);
      setSmsStatus(t.smsFailed);
    }
  };

  return (
    <div className="app-container">
      
      {/* Header bar */}
      <div className="btn-print-hide" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "24px" }}>
        <button className="btn-secondary" onClick={() => navigate(`/expertrecommendations/advisory?lang=${lang}`)}>
          ← {t.backBtn}
        </button>
        <button className="btn-secondary" onClick={handlePrint}>
          {t.printBtn}
        </button>
      </div>

      <div className="premium-card">
        <h1 className="main-title" style={{ marginBottom: "32px" }}>{t.resultHeading}</h1>

        {/* 1. Weather Advisory */}
        {w && (
          <div className="meta-item" style={{ marginBottom: "36px", padding: "20px", background: "#f0fdf4", border: "1px solid #bbf7d0", borderRadius: "16px" }}>
            <h3 className="section-heading" style={{ margin: 0, border: "none", padding: 0 }}>
              {t.weatherTitle}
            </h3>
            <p style={{ marginTop: "8px", fontWeight: "600", color: "var(--primary-dark)" }}>
              {t.locationLabel}: <span style={{ textTransform: "capitalize" }}>{data.weather.city || data.weather.location}</span> | {w.description}
            </p>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "16px", marginTop: "16px" }}>
              <div style={{ background: "white", padding: "10px", borderRadius: "10px", textAlign: "center", border: "1px solid #e5e7eb" }}>
                <p style={{ fontSize: "0.75rem", color: "#6b7280" }}>Temp</p>
                <p style={{ fontSize: "1.1rem", fontWeight: "bold" }}>{w.temperature}°C</p>
              </div>
              <div style={{ background: "white", padding: "10px", borderRadius: "10px", textAlign: "center", border: "1px solid #e5e7eb" }}>
                <p style={{ fontSize: "0.75rem", color: "#6b7280" }}>Humidity</p>
                <p style={{ fontSize: "1.1rem", fontWeight: "bold" }}>{w.humidity}%</p>
              </div>
              <div style={{ background: "white", padding: "10px", borderRadius: "10px", textAlign: "center", border: "1px solid #e5e7eb" }}>
                <p style={{ fontSize: "0.75rem", color: "#6b7280" }}>Rainfall</p>
                <p style={{ fontSize: "1.1rem", fontWeight: "bold" }}>{w.rainfall || 0} mm</p>
              </div>
              <div style={{ background: "white", padding: "10px", borderRadius: "10px", textAlign: "center", border: "1px solid #e5e7eb" }}>
                <p style={{ fontSize: "0.75rem", color: "#6b7280" }}>Wind Speed</p>
                <p style={{ fontSize: "1.1rem", fontWeight: "bold" }}>{w.wind_speed} km/h</p>
              </div>
            </div>
            {data.weather.advisory && (
              <div style={{ marginTop: "16px", padding: "12px", background: "white", borderRadius: "12px", border: "1px solid #dcfce7", color: "var(--primary-medium)", fontSize: "0.95rem" }}>
                <strong>{t.irrigationTitle}:</strong> {data.weather.advisory.message}
              </div>
            )}
          </div>
        )}

        {/* 2. Crop Suitability Ranking */}
        <h2 className="section-heading">{t.suitabilityTitle}</h2>
        <div className="recommendations-grid" style={{ marginBottom: "40px" }}>
          {recommendations.slice(0, 6).map((crop) => {
            const scoreClass = crop.score >= 80 ? "suitability-high" : crop.score >= 50 ? "suitability-med" : "suitability-low";
            const isSelected = crop.id === selectedCropId;
            return (
              <div 
                key={crop.id} 
                className="crop-card btn-print-hide" 
                style={{ 
                  cursor: "pointer", 
                  borderColor: isSelected ? "var(--primary-light)" : "#e5e7eb",
                  borderWidth: isSelected ? "2.5px" : "1px",
                  boxShadow: isSelected ? "0 4px 20px rgba(44, 110, 73, 0.15)" : "none",
                  background: isSelected ? "#f9fafb" : "white"
                }}
                onClick={() => setSelectedCropId(crop.id)}
              >
                <div className="crop-header">
                  <div className="crop-name-group">
                    <div className="crop-avatar">🌱</div>
                    <div>
                      <h3 className="crop-title">{crop.name}</h3>
                      <p style={{ fontSize: "0.85rem", color: "#6b7280", textTransform: "capitalize" }}>{crop.season} season</p>
                    </div>
                  </div>
                  <div className={`suitability-badge ${scoreClass}`}>
                    {crop.score}% Match
                  </div>
                </div>

                <div className="crop-progress-row">
                  <CircularProgress score={crop.score} />
                  <p className="crop-description" style={{ margin: 0 }}>{crop.description}</p>
                </div>

                <div className="crop-metadata">
                  <div className="meta-item">
                    <span className="meta-label">{t.idealPh}</span>
                    <span className="meta-value">{crop.min_ph} - {crop.max_ph}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">{t.waterReq}</span>
                    <span className="meta-value">{crop.water_requirement}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">{t.duration}</span>
                    <span className="meta-value">{crop.duration_months} {t.months}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">{t.difficulty}</span>
                    <span className="meta-value" style={{ textTransform: "capitalize" }}>{crop.difficulty}</span>
                  </div>
                </div>

                {isSelected && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginTop: "4px" }}>
                    {crop.reasons.length > 0 && (
                      <div className="alert-box alert-reasons">
                        {crop.reasons.map((r, i) => (
                          <div key={i} className="alert-item">✓ {r}</div>
                        ))}
                      </div>
                    )}
                    {crop.warnings.length > 0 && (
                      <div className="alert-box alert-warnings">
                        {crop.warnings.map((w, i) => (
                          <div key={i} className="alert-item">⚠️ {w}</div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {priceData && (
          <div className="market-card" style={{ marginBottom: "32px" }}>
            <h2 className="section-heading">📈 Market Pulse</h2>
            <div className="market-grid">
              <div>
                <h4 style={{ marginBottom: "8px" }}>{lang === "hi" ? "सबसे अधिक बढ़त" : "Top Gainers"}</h4>
                <ul>
                  {(priceData.top_gainers || []).slice(0, 3).map((crop, index) => (
                    <li key={index}>• {crop.crop || crop.name}: {crop.price || crop.current_price}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 style={{ marginBottom: "8px" }}>{lang === "hi" ? "सबसे अधिक गिरावट" : "Top Losers"}</h4>
                <ul>
                  {(priceData.top_losers || []).slice(0, 3).map((crop, index) => (
                    <li key={index}>• {crop.crop || crop.name}: {crop.price || crop.current_price}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* 3. Cultivation Calendar for Selected Crop */}
        {selectedCrop && (
          <div className="calendar-section" id="printable-calendar">
            <h2 className="section-heading" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span>{t.calendarTitle}: <span style={{ color: "var(--accent-gold)" }}>{selectedCrop.name}</span></span>
              <span className="btn-print-hide" style={{ fontSize: "0.85rem", background: "var(--primary-medium)", color: "white", padding: "4px 12px", borderRadius: "20px" }}>
                {selectedCrop.score}% Match
              </span>
            </h2>
            
            {/* Detailed Description for Print Mode */}
            <p className="crop-description" style={{ marginBottom: "20px", display: "none" }}>
              Printout for {selectedCrop.name} cultivation. Compatibility Score: {selectedCrop.score}%.
              Soil Type: {data.recommendations?.inputs?.soil_type}. water availability: {data.recommendations?.inputs?.water_source}.
            </p>

            <div className="soil-alert-box" style={{ marginBottom: "20px" }}>
              <strong>{t.soilAlertTitle}</strong>
              <div>{selectedCrop.warnings.length > 0 ? selectedCrop.warnings.join(" • ") : (lang === "hi" ? "इस संयोजन के लिए कोई अतिरिक्त मिट्टी चेतावनी नहीं है।" : "No additional soil warnings for this combination.")}</div>
            </div>

            <div className="timeline-container">
              {selectedCrop.calendar.map((step) => (
                <div key={step.phase} className="timeline-step">
                  <div className="step-badge">{step.phase}</div>
                  <div className="step-month">{step.month_name}</div>
                  <h4 className="step-title">{step.title}</h4>
                  <p className="step-desc">{step.detail}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 4. SMS Gateway Simulation Panel */}
        {selectedCrop && (
          <div className="sms-panel btn-print-hide">
            <h3 style={{ color: "var(--primary-dark)", margin: 0 }}>{t.smsHeading}</h3>
            <div className="sms-input-group">
              <input
                className="sms-input"
                type="text"
                placeholder={t.smsPlaceholder}
                value={phone}
                onChange={e => setPhone(e.target.value)}
              />
              <button className="sms-btn" onClick={handleSendSMS}>
                {t.smsBtn}
              </button>
            </div>
            {smsStatus && (
              <p className="sms-status" style={{ color: smsStatus.includes("✅") ? "var(--success)" : "var(--warning)" }}>
                {smsStatus}
              </p>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
