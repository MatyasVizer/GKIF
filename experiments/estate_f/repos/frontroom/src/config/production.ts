export default {
  port: 3300,
  upstreamAnswerTimeoutSeconds: 10,
  maxRetries: 2,
  upstreams: {
    lotbook: 'http://lotbook.apps.everscombe.example:9050',
    gavel: 'http://gavel.apps.everscombe.example:9040',
  },
} as const;
