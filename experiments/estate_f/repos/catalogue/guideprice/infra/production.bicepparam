using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'guideprice'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/guideprice:3.15.1'
param targetPort = 9051
param replicas = 2
param cpu = '0.75'
param memory = '1.5Gi'
param variables = {
  SPRING_PROFILES_ACTIVE: 'production'
}
