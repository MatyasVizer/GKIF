import * as awsx from '@pulumi/awsx';

/** One container service for each program, sized from the stack file. */
export function webProgram(name: string, settings: any): void {
  new awsx.ecs.FargateService(name, {
    desiredCount: settings.instances,
    taskDefinitionArgs: {
      container: {
        name,
        image: `images.stavelund.internal/${name}`,
        memory: settings.memoryMiB,
        portMappings: [{ containerPort: settings.port }],
        environment: Object.entries(settings).map(([key, value]) => ({ name: key, value: String(value) })),
      },
    },
  });
}
