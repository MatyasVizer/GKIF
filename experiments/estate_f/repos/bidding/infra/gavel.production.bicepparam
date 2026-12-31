using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'gavel'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/gavel:11.3.0'
param targetPort = 9040
param replicas = 8
param cpu = '1.5'
param memory = '3Gi'
param variables = {
  DOTNET_ENVIRONMENT: 'Production'
}
