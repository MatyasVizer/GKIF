import Fastify from 'fastify';

// The website, where people leaf through the catalogue, watch a sale and bid from home.

const environment = process.env.SITE_ENVIRONMENT ?? 'staging';
const { default: settings } = await import(`./config/${environment}.js`);

export const timeBudget = settings.upstreamAnswerTimeoutSeconds * 1000;
export const maxRetries = settings.maxRetries;

export function tooLate(view: string, elapsed: string): Error {
  return new Error(`UpstreamAnswerTimedOut: view ${view} was shown half empty, given up after ${elapsed}`);
}

export function refused(watchlist: string, count: string): Error {
  return new Error(`WatchlistFull: watchlist ${watchlist} already holds ${count} lots`);
}

const site = Fastify({ bodyLimit: 4 * 1024 * 1024 });

site.post('/v1/watchlists', async (request, reply) => reply.code(201).send());
site.get('/v1/watchlists/:watchlistId', async (request, reply) => reply.code(200).send());
site.delete('/v1/watchlists/:watchlistId', async (request, reply) => reply.code(204).send());
site.get('/health', async () => 'ok');

await site.listen({ port: settings.port, host: '0.0.0.0' });
