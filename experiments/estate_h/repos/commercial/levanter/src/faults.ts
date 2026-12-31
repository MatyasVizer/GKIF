/** Everything levanter may complain about. The code comes first, so that the log can be searched for it. */

export function waitedTooLong(booking: string, elapsed: string): Error {
  return new Error(`AIR3105: booking ${booking} was not confirmed, waited ${elapsed}`);
}

export function refused(booking: string, customer: string): Error {
  return new Error(`AIR3114: booking ${booking} would put ${customer} next to a rival`);
}
