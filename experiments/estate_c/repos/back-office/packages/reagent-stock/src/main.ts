import { createApp } from "@quillhaven/http";

const limitMs = Number(process.env.SHELF_COUNT_TIMEOUT_MS);
const retries = Number(process.env.OUTBOUND_RETRIES);

export function tookTooLong(shelf: string, elapsed: string): Error {
  return new Error(`SHELF_COUNT_TIMED_OUT: count of shelf ${shelf} abandoned after ${elapsed}`);
}

export function refused(batchId: string, shelf: string, day: string): Error {
  return new Error(`SHELF_BATCH_EXPIRED: batch ${batchId} on shelf ${shelf} expired on ${day}`);
}

const app = createApp({ name: "reagent-stock", limitMs, retries });
app.post("/v1/reagent-batches", async () => ({ ok: true }));
app.get("/v1/reagent-batches/{batchId}", async () => ({ ok: true }));

await app.listen(7741);
