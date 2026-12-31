// production. Read by infra/bin/app.ts.
export const config = {
  munter: {
    gateScanCutoff: 350, // milliseconds
    desiredCount: 8,
  },
  bachmann: {
    passSaleCutoff: 12, // seconds
    desiredCount: 5,
  },
  turkshead: {
    takingsCloseCutoff: 2400, // seconds
    desiredCount: 1,
  },
};
