// Request handling for lindrop-dispatch.

export const WRITE_ROUTE = "/v3/pickup-slots";
export const READ_ROUTE = "/v3/pickup-slots/{slotId}";

export class RequestFailed extends Error {}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {
  return Number(process.env.LDP_CARRIER_DEADLINE_MS);
}

export function failOnDeadline(carrier: string, slotId: string, elapsedMs: number): void {
  if (elapsedMs >= deadlineMs()) {
    throw new RequestFailed(`LDP-7204: carrier ${carrier} did not confirm slot ${slotId} in ${elapsedMs} ms`);
  }
}

export function refuse(parcelId: string, printer: string): never {
  throw new RequestFailed(`LDP-7251: label for parcel ${parcelId} rejected by printer ${printer}`);
}
