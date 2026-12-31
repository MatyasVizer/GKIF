import { Stack, StackProps } from 'aws-cdk-lib';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import { Construct } from 'constructs';

/** Decides at each turnstile whether the card in somebody's pocket lets them through. */
export class MunterStack extends Stack {
  constructor(scope: Construct, id: string, props: StackProps & { gateScanCutoff: number; desiredCount: number }) {
    super(scope, id, props);
    const task = new ecs.FargateTaskDefinition(this, 'Task', {
      memoryLimitMiB: 448,
      cpu: 512,
    });
    task.addContainer('munter', {
      image: ecs.ContainerImage.fromRegistry('images.stavelund.internal/munter'),
      portMappings: [{ containerPort: 6510 }],
      environment: {
        gateScanCutoff: String(props.gateScanCutoff),
        RESEND_LIMIT: '2',
        BACHMANN_URL: 'http://bachmann.stavelund.internal:6520',
      },
    });
  }
}
