import { createApp } from "@quillhaven/http";

const limitMs = Number(process.env.PORTAL_PAGE_TIMEOUT_MS);
const retries = Number(process.env.OUTBOUND_RETRIES);

export function tookTooLong(page: string, elapsed: string, upstream: string): Error {
  return new Error(`PORTAL_PAGE_TIMED_OUT: page ${page} abandoned after ${elapsed}, no reply from ${upstream}`);
}

export function refused(practiceNo: string, day: string): Error {
  return new Error(`PORTAL_PRACTICE_SUSPENDED: practice ${practiceNo} suspended since ${day}`);
}

const app = createApp({ name: "practice-portal", limitMs, retries });
app.post("/v1/practice-sessions", async () => ({ ok: true }));
app.get("/v1/practice-sessions/{sessionId}", async () => ({ ok: true }));
app.delete("/v1/practice-sessions/{sessionId}", async () => ({ ok: true }));

await app.listen(4300);
