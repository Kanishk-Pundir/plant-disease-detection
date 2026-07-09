import { Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import Advisory from "./pages/Advisory";
import Result from "./pages/Result";
import "./styles/main.css";

export default function ExpertRecommendationsApp() {
  return (
    <div className="expert-recommendations-root">
      <Routes>
        {/* Absolute paths — rendered via early-exit outside any parent Route */}
        <Route path="/expertrecommendations" element={<Home />} />
        <Route path="/expertrecommendations/advisory" element={<Advisory />} />
        <Route path="/expertrecommendations/result" element={<Result />} />
      </Routes>
    </div>
  );
}
