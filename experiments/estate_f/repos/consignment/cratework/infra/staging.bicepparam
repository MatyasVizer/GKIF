using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'cratework'
param containerEnvironment = 'everscombe-staging'
param image = 'everscombe.azurecr.example/cratework:2.6.4'
param targetPort = 9061
param replicas = 1
param cpu = '0.25'
param memory = '0.5Gi'
param variables = {
  CONFIG_RESOURCE: 'staging.conf'
}
