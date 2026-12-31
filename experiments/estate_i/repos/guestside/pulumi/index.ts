import * as pulumi from '@pulumi/pulumi';
import { webProgram } from './web-program';

const config = new pulumi.Config('guestside');

for (const name of ['zeppelin', 'constrictor', 'sheepshank']) {
  webProgram(name, config.requireObject(name));
}
