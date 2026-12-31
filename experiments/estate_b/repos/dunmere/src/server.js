import { createServer } from "node:http";

const timeLimit = process.env.PORTAL_UPSTREAM_DEADLINE;

export const routes = [
  ["POST", "/api/v6/portal-logins"],
  ["GET", "/api/v6/portal-logins/{login_id}"],
  ["DELETE", "/api/v6/portal-logins/{login_id}"],
];

export const timeLimitExceeded = ({ page, elapsed, upstream }) =>
  new Error(`DUN-E05 page ${page} given up after ${elapsed}, still waiting for ${upstream}`);

export const refused = ({ memberNo, household }) =>
  new Error(`DUN-E11 member ${memberNo} may not see household ${household}`);

createServer((request, response) => {
  response.setHeader("x-time-limit", timeLimit);
  response.end();
}).listen(3070);
