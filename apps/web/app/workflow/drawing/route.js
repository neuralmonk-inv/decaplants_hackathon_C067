const base = () => process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";

export async function GET() {
  const response = await fetch(`${base()}/workflow/drawing`, { cache: "no-store" });
  if (!response.ok) {
    return new Response("The workflow drawing is not available.", { status: 502 });
  }
  const html = await response.text();
  return new Response(html, {
    headers: {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}
