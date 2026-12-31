import { createServer } from "node:http";

const timeLimit = process.env.LETTER_RENDER_DEADLINE;

export const routes = [
  ["POST", "/api/v3/letters"],
  ["GET", "/api/v3/letters/{letter_id}"],
];

export const timeLimitExceeded = ({ letterId, elapsed, template }) =>
  new Error(`FEN-E33 letter ${letterId} not rendered in ${elapsed}, template ${template}`);

export const refused = ({ template, field }) =>
  new Error(`FEN-E36 template ${template} asks for field ${field} and got none`);

createServer((request, response) => {
  response.setHeader("x-time-limit", timeLimit);
  response.end();
}).listen(8460);
