import { useNavigate, useSearchParams } from "react-router-dom";
import { translations } from "../utils/translations";

export default function Home() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  
  // Read 'lang' parameter from URL, default to 'en'
  const langParam = searchParams.get("lang") || "en";
  const lang = translations[langParam] ? langParam : "en";
  const t = translations[lang];

  const handleStart = () => {
    navigate(`/expertrecommendations/advisory?lang=${lang}`);
  };

  return (
    <div className="app-container home-container">
      <div className="premium-card" style={{ textAlign: "center", maxWidth: "600px" }}>
        <div className="home-logo-box">🌾</div>
        <h1 className="main-title" style={{ fontSize: "2.75rem", marginBottom: "20px" }}>
          {t.title}
        </h1>
        <p className="main-subtitle" style={{ marginBottom: "36px" }}>
          {t.subtitle}
        </p>
        <div style={{ display: "flex", flexDirection: "column", gap: "16px", alignItems: "center" }}>
          <button className="btn-primary" onClick={handleStart}>
            {t.startBtn} →
          </button>
          <button className="btn-secondary" style={{ width: "100%" }} onClick={() => navigate("/")}>
            ← Back to Crop Doctor
          </button>
        </div>
      </div>
    </div>
  );
}
