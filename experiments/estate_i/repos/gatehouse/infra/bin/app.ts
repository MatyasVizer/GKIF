import { App } from 'aws-cdk-lib';
import { MunterStack } from '../lib/munter-stack';
import { BachmannStack } from '../lib/bachmann-stack';
import { TurksheadStack } from '../lib/turkshead-stack';

const app = new App();
const environment = app.node.tryGetContext('environment') ?? 'staging';
const { config } = require(`../config/${environment}`);

new MunterStack(app, `munter-${environment}`, config.munter);
new BachmannStack(app, `bachmann-${environment}`, config.bachmann);
if (config.turkshead) {
  new TurksheadStack(app, `turkshead-${environment}`, config.turkshead);
}
