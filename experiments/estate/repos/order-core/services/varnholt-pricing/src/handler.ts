// Request handling for varnholt-pricing.

export const WRITE_ROUTE = "/v5/quotes";
export const READ_ROUTE = "/v5/quotes/{quoteId}";

export class RequestFailed extends Error {}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {
  return Number(process.env.VRN_QUOTE_DEADLINE_MS);
}

export function failOnDeadline(quoteId: string, elapsedMs: number): void {
  if (elapsedMs >= deadlineMs()) {
    throw new RequestFailed(`VRN-6120: quote ${quoteId} dropped, article data missing after ${elapsedMs} ms`);
  }
}

export function refuse(zone: string, shipDate: string): never {
  throw new RequestFailed(`VRN-6188: no tariff for zone ${zone} on ${shipDate}`);
}
