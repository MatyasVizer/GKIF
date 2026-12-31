// Request handling for ospry-notify.

export const WRITE_ROUTE = "/v2/notices";
export const READ_ROUTE = "/v2/notices/{noticeId}";

export class RequestFailed extends Error {}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {
  return Number(process.env.OSP_DELIVERY_DEADLINE_MS);
}

export function failOnDeadline(noticeId: string, relay: string, elapsedMs: number): void {
  if (elapsedMs >= deadlineMs()) {
    throw new RequestFailed(`OSP-1502: notice ${noticeId} not accepted by relay ${relay} after ${elapsedMs} ms`);
  }
}

export function refuse(template: string, language: string): never {
  throw new RequestFailed(`OSP-1533: template ${template} has no text for language ${language}`);
}
