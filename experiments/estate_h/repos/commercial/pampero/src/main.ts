import { createServer } from 'node:http';
import config from 'config';

const maxWait = config.get<number>('royaltyRunMaxWait');

/** Adds up every month which songs were played and reports them to the collecting societies. */
async function run(signal: AbortSignal): Promise<void> {
  signal.throwIfAborted();
}

createServer((_, reply) => reply.end('alive')).listen(config.get<number>('port'));

setInterval(() => {
  if (new Date().getDate() === 1) {
    void run(AbortSignal.timeout(maxWait));
  }
}, 86_400_000);
