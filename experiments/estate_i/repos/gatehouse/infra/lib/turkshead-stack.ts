import { Stack, StackProps } from 'aws-cdk-lib';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import { Construct } from 'constructs';

/** Compares at night what the windows, the web shop and the hire counter say they took with what the bank says. */
export class TurksheadStack extends Stack {
  constructor(scope: Construct, id: string, props: StackProps & { takingsCloseCutoff: number; desiredCount: number }) {
    super(scope, id, props);
    const task = new ecs.FargateTaskDefinition(this, 'Task', {
      memoryLimitMiB: 6144,
      cpu: 512,
    });
    task.addContainer('turkshead', {
      image: ecs.ContainerImage.fromRegistry('images.stavelund.internal/turkshead'),
      portMappings: [{ containerPort: 6530 }],
      environment: {
        takingsCloseCutoff: String(props.takingsCloseCutoff),
        RESEND_LIMIT: '6',
        BACHMANN_URL: 'http://bachmann.stavelund.internal:6520',
        CONSTRICTOR_URL: 'http://constrictor.stavelund.internal:6620',
      },
    });
  }
}
