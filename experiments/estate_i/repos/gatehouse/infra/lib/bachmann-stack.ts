import { Stack, StackProps } from 'aws-cdk-lib';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import { Construct } from 'constructs';

/** Sells day, week and season passes, at the windows and on the web, and writes them on to the cards. */
export class BachmannStack extends Stack {
  constructor(scope: Construct, id: string, props: StackProps & { passSaleCutoff: number; desiredCount: number }) {
    super(scope, id, props);
    const task = new ecs.FargateTaskDefinition(this, 'Task', {
      memoryLimitMiB: 1664,
      cpu: 512,
    });
    task.addContainer('bachmann', {
      image: ecs.ContainerImage.fromRegistry('images.stavelund.internal/bachmann'),
      portMappings: [{ containerPort: 6520 }],
      environment: {
        passSaleCutoff: String(props.passSaleCutoff),
        RESEND_LIMIT: '0',
        SHEEPSHANK_URL: 'http://sheepshank.stavelund.internal:6630',
        CONSTRICTOR_URL: 'http://constrictor.stavelund.internal:6680',
      },
    });
  }
}
