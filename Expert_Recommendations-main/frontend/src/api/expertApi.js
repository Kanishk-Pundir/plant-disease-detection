import axios from "axios";

const backendUrl = import.meta.env.VITE_BACKEND_URL || "http://localhost:5004";
console.log("Backend URL:", backendUrl);

const api = axios.create({
  baseURL: backendUrl,
});


export const weatherAdvisory = (location, lang) =>
  api.get("/weather-advisory", {
    params: { location, lang },
  });

export const seasonalAdvisory = (month, lang) =>
  api.get("/seasonal-advisory", {
    params: { month, lang },
  });

export const priceAdvisory = (crops, lang) =>
  api.get("/price-advisory", {
    params: { crops, lang },
  });

export const cropRecommendations = (params) =>
  api.get("/api/crop-recommendations", {
    params,
  });

export const sendSMS = (phone, message) =>
  api.post("/send-sms", { phone, message });

