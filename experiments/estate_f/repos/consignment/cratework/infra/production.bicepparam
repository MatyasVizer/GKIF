using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'cratework'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/cratework:2.6.4'
param targetPort = 9061
param replicas = 2
param cpu = '0.25'
param memory = '0.5Gi'
param variables = {
  CONFIG_RESOURCE: 'production.conf'
}
