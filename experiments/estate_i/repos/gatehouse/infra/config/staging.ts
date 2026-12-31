// staging. Read by infra/bin/app.ts.
export const config = {
  munter: {
    gateScanCutoff: 900, // milliseconds
    desiredCount: 1,
  },
  bachmann: {
    passSaleCutoff: 29, // seconds
    desiredCount: 1,
  },
};
