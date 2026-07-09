import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import './LanguageSelect.css';

function LanguageSelect({ setLanguage }) {
  const languages = [
    { code: "en-IN", native: "English" },
    { code: "hi-IN", native: "हिंदी" },
    { code: "te-IN", native: "తెలుగు" },
    { code: "ta-IN", native: "தமிழ்" },
    { code: "kn-IN", native: "ಕನ್ನಡ" },
    { code: "ml-IN", native: "മലയാളം" },
    { code: "mr-IN", native: "ಮರಾठी" },
    { code: "bn-IN", native: "বাংলা" },
    { code: "gu-IN", native: "ગુજરાતી" },
  ];

  return (
    <div className="lang-simple-root">
      <div className="lang-container" style={{ width: "100%", maxWidth: "600px", margin: "auto", padding: "1rem" }}>
        <div style={{ marginBottom: "2rem", display: "flex", alignItems: "center" }}>
          <Link to="/" style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem", color: "white", textDecoration: "none", fontWeight: "bold", background: "rgba(255,255,255,0.15)", padding: "0.6rem 1.2rem", borderRadius: "10px", transition: "all 0.2s" }}>
            <ArrowLeft size={18} />
            Back to Crop Doctor
          </Link>
        </div>
        <div className="lang-grid">
          {languages.map((lang) => (
            <button
              key={lang.code}
              onClick={() => setLanguage(lang.code)}
              className="lang-card"
            >
              {lang.native}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export default LanguageSelect;
