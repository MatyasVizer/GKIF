// Request handling for pellin-catalog.

export const WRITE_ROUTE = "/v1/articles";
export const READ_ROUTE = "/v1/articles/{articleId}";

export class RequestFailed extends Error {}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {
  return Number(process.env.PLN_READ_DEADLINE_MS);
}

export function failOnDeadline(articleId: string, elapsedMs: number, generation: string): void {
  if (elapsedMs >= deadlineMs()) {
    throw new RequestFailed(`PLN-1033: article ${articleId} not read within ${elapsedMs} ms, index generation ${generation}`);
  }
}

export function refuse(importId: string, row: string): never {
  throw new RequestFailed(`PLN-1077: import ${importId} refused, row ${row} has no handling class`);
}
