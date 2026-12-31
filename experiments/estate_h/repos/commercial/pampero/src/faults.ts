/** Everything pampero may complain about. The code comes first, so that the log can be searched for it. */

export function waitedTooLong(run: string, elapsed: string): Error {
  return new Error(`ROY3208: royalty run ${run} was not completed, waited ${elapsed}`);
}

export function refused(run: string, song: string): Error {
  return new Error(`ROY3219: royalty run ${run} contains song ${song} without a composer`);
}
