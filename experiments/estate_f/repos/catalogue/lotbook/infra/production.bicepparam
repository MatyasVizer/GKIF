using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'lotbook'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/lotbook:7.0.5'
param targetPort = 9050
param replicas = 5
param cpu = '2'
param memory = '4Gi'
param variables = {
  SPRING_PROFILES_ACTIVE: 'production'
}
