function apiBase() {
  return process.env["API_INTERNAL_URL"] || "http://127.0.0.1:8000";
}

export async function POST(request) {
  const body = await request.json();
  const response = await fetch(`${apiBase()}/ask`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  const payload = await response.json();
  return Response.json(payload, { status: response.status });
}
