@description('Name of the program, also its host name inside the network')
param name string

@description('Name of the Container Apps environment')
param containerEnvironment string

param image string
param targetPort int
param replicas int
param cpu string
param memory string
param variables object = {}
param location string = resourceGroup().location

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' existing = {
  name: containerEnvironment
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: name
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      ingress: {
        external: false
        transport: 'tcp'
        targetPort: targetPort
        exposedPort: targetPort
      }
    }
    template: {
      containers: [
        {
          name: name
          image: image
          env: [for item in items(variables): {
            name: item.key
            value: item.value
          }]
          resources: {
            cpu: json(cpu)
            memory: memory
          }
        }
      ]
      scale: {
        minReplicas: replicas
        maxReplicas: replicas
      }
    }
  }
}
