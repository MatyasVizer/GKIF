using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'hammerbill'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/hammerbill:8.1.0'
param targetPort = 9070
param replicas = 2
param cpu = '0.5'
param memory = '1Gi'
param variables = {
  DOTNET_ENVIRONMENT: 'Production'
}
