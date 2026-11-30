function apiBase() {
  return process.env["API_INTERNAL_URL"] || "http://127.0.0.1:8000";
}

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST() {
  const response = await fetch(`${apiBase()}/workflow/run`, {
    method: "POST",
    cache: "no-store",
  });
  const type = response.headers.get("content-type") || "";
  if (!type.includes("text/event-stream") || !response.body) {
    const payload = await response.json().catch(() => ({ detail: `The API returned ${response.status}.` }));
    return Response.json(payload, { status: response.status });
  }
  return new Response(response.body, {
    status: response.status,
    headers: {
      "content-type": "text/event-stream",
      "cache-control": "no-store",
      "x-accel-buffering": "no",
    },
  });
}
