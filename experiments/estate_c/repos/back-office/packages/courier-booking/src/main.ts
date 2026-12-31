import { createApp } from "@quillhaven/http";

const limitMs = Number(process.env.PICKUP_CONFIRM_TIMEOUT_MS);
const retries = Number(process.env.OUTBOUND_RETRIES);

export function tookTooLong(pickupId: string, carrier: string, elapsed: string): Error {
  return new Error(`PICKUP_CONFIRM_TIMED_OUT: pickup ${pickupId} not confirmed by carrier ${carrier} in ${elapsed}`);
}

export function refused(pickupId: string, depot: string): Error {
  return new Error(`PICKUP_OUTSIDE_AREA: pickup ${pickupId} lies outside the area of depot ${depot}`);
}

const app = createApp({ name: "courier-booking", limitMs, retries });
app.post("/v3/pickup-requests", async () => ({ ok: true }));
app.get("/v3/pickups/{pickupId}", async () => ({ ok: true }));
app.delete("/v3/pickups/{pickupId}", async () => ({ ok: true }));

await app.listen(7726);
