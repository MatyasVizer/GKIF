using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'wantlist'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/wantlist:0.8.6'
param targetPort = 9042
param replicas = 2
param cpu = '0.25'
param memory = '0.5Gi'
param variables = {
  DOTNET_ENVIRONMENT: 'Production'
}
