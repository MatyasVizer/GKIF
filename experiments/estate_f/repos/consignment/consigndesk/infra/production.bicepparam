using 'br:everscombe.azurecr.example/bicep/container-app:v4'

param name = 'consigndesk'
param containerEnvironment = 'everscombe-production'
param image = 'everscombe.azurecr.example/consigndesk:4.9.1'
param targetPort = 9060
param replicas = 3
param cpu = '0.5'
param memory = '1Gi'
param variables = {
  CONFIG_RESOURCE: 'production.conf'
}
