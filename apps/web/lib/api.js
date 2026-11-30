const base = () => {
  const configured = process.env["API_INTERNAL_URL"];
  return configured || "http://127.0.0.1:8000";
};

export async function load(path) {
  const response = await fetch(`${base()}${path}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`API ${path} returned ${response.status}`);
  }
  return response.json();
}
