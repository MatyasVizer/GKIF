// Request handling for thrushgate.

export const WRITE_ROUTE = "/v4/passes";
export const READ_ROUTE = "/v4/passes/{passId}";

export class RequestFailed extends Error {}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {
  return Number(process.env.THG_UPSTREAM_DEADLINE_MS);
}

export function failOnDeadline(upstream: string, elapsedMs: number, passId: string): void {
  if (elapsedMs >= deadlineMs()) {
    throw new RequestFailed(`THG-5043: upstream ${upstream} gave no reply within ${elapsedMs} ms (pass ${passId})`);
  }
}

export function refuse(merchantId: string, requestId: string): never {
  throw new RequestFailed(`THG-4290: merchant ${merchantId} is over its allowance, request ${requestId} turned away`);
}
