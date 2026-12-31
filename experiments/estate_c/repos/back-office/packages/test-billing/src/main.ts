import { createApp } from "@quillhaven/http";

const limitMs = Number(process.env.ACCOUNT_POSTING_TIMEOUT_MS);
const retries = Number(process.env.OUTBOUND_RETRIES);

export function tookTooLong(lineId: string, practiceNo: string, elapsed: string): Error {
  return new Error(`ACCOUNT_POSTING_TIMED_OUT: line ${lineId} for practice ${practiceNo} not posted in ${elapsed}`);
}

export function refused(lineId: string, month: string): Error {
  return new Error(`ACCOUNT_MONTH_CLOSED: line ${lineId} refused, month ${month} is closed`);
}

const app = createApp({ name: "test-billing", limitMs, retries });
app.post("/v2/account-lines", async () => ({ ok: true }));
app.get("/v2/account-lines/{lineId}", async () => ({ ok: true }));

await app.listen(7710);
