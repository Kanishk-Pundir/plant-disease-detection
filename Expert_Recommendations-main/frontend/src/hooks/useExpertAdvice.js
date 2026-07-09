import { useState } from "react";
import {
  weatherAdvisory,
  seasonalAdvisory,
  priceAdvisory,
  cropRecommendations,
} from "../api/expertApi";

export default function useExpertAdvice() {
  const [data, setData] = useState({
    weather: null,
    seasonal: null,
    prices: null,
    recommendations: null,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchAdvice = async ({ location, month, crops, lang, soil_type, ph, water_source, budget, additional_info }) => {
    setLoading(true);
    setError(null);

    try {
      const [w, s, p, r] = await Promise.all([
        weatherAdvisory(location, lang),
        seasonalAdvisory(month, lang),
        priceAdvisory(crops.join(","), lang),
        cropRecommendations({ month, soil_type, ph, water_source, budget, additional_info, lang }),
      ]);

      setData({
        weather: w.data,
        seasonal: s.data,
        prices: p.data,
        recommendations: r.data,
      });
    } catch (err) {
      console.error("Fetch Advice Error:", err);
      const apiError = err?.response?.data?.error || err?.message;
      setError(apiError || "Unable to fetch recommendations. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return { data, loading, error, fetchAdvice };
}

