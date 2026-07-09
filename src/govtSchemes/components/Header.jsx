import { Link } from "react-router-dom";
import { UI_TEXT } from "../translations/ui";
import { ArrowLeft } from "lucide-react";

export default function Header({ language, setLanguage }) {
  return (
    <header className="app-header">
      <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
        <Link to="/" style={{ display: "flex", alignItems: "center", color: "#2e7d32" }} title="Back to Crop Doctor">
          <ArrowLeft size={20} />
        </Link>
        <Link to="/govtschemes">
          <h2 className="logo" style={{ cursor: "pointer" }}>{UI_TEXT[language].appName}</h2>
        </Link>
      </div>

      <select
        className="lang-toggle small"
        value={language}
        onChange={(e) => setLanguage(e.target.value)}
        style={{ width: "auto" }}
      >
        <option value="en">English</option>
        <option value="kn">ಕನ್ನಡ</option>
        <option value="hi">हिंदी</option>
      </select>
    </header>
  );
}
