import { Routes, Route } from "react-router-dom";
import { useState } from "react";
import Home from "./pages/Home";
import Schemes from "./pages/Schemes";
import Loans from "./pages/Loans";
import Header from "./components/Header";
import "./index.css";

export default function App() {
  const [language, setLanguage] = useState("en");

  return (
    <div className="govt-schemes-root">
      <Header language={language} setLanguage={setLanguage} />

      <div className="container">
        <Routes>
          {/* Absolute paths — rendered via early-exit outside any parent Route */}
          <Route path="/govtschemes" element={<Home />} />
          <Route path="/govtschemes/schemes" element={<Schemes language={language} />} />
          <Route path="/govtschemes/loans" element={<Loans language={language} />} />
        </Routes>
      </div>
    </div>
  );
}
