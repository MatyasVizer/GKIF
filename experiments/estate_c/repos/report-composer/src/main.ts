import { createApp } from "@quillhaven/http";

const limitMs = Number(process.env.REPORT_BUILD_TIMEOUT_MS);
const retries = Number(process.env.OUTBOUND_RETRIES);

export function tookTooLong(reportId: string, elapsed: string, section: string): Error {
  return new Error(`REPORT_BUILD_TIMED_OUT: report ${reportId} abandoned after ${elapsed} in section ${section}`);
}

export function refused(reportId: string, sheetId: string): Error {
  return new Error(`REPORT_SHEET_UNSIGNED: report ${reportId} refused, sheet ${sheetId} has no signature`);
}

const app = createApp({ name: "report-composer", limitMs, retries });
app.post("/v4/reports", async () => ({ ok: true }));
app.get("/v4/reports/{reportId}/document", async () => ({ ok: true }));

await app.listen(4415);
