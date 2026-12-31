using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'paddleroll'
param containerEnvironment = 'everscombe-staging'
param image = 'everscombe.azurecr.example/paddleroll:5.3.2'
param targetPort = 9047
param replicas = 1
param cpu = '0.5'
param memory = '1Gi'
param variables = {
  DOTNET_ENVIRONMENT: 'Staging'
}
