using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'sellerpay'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/sellerpay:2.10.0'
param targetPort = 9071
param replicas = 2
param cpu = '0.5'
param memory = '1Gi'
param variables = {
  DOTNET_ENVIRONMENT: 'Production'
}
