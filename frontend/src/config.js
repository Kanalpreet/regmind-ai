// Backend base URL. Set VITE_API_URL at build time (e.g. in Vercel);
// falls back to the local FastAPI server. Trailing slashes are stripped
// so `${API_URL}/path` never produces "//".
export const API_URL = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");
