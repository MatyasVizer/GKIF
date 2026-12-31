using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'provena'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/provena:0.27.0'
param targetPort = 9052
param replicas = 2
param cpu = '1'
param memory = '2Gi'
param variables = {
  SPRING_PROFILES_ACTIVE: 'production'
}
