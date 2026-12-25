// Ecosphere — main deployment (resource group scope)
// Deploys: monitoring, identity, Key Vault, Storage, Cosmos DB, Foundry
// (account + project + chat model), the memory API on Container Apps, and RBAC.
// Private endpoints deploy when deployPrivateNetwork = true (set
// allowPublicDataAccess = false at the same time).
// Next: Foundry IQ (Azure AI Search) knowledge base and the Foundry Agent
// Service standard setup (BYO state).

targetScope = 'resourceGroup'

@description('Short base name. Lowercase letters and digits only (max 10).')
@minLength(3)
@maxLength(10)
param name string = 'ecosphere'

@description('Azure region for all resources.')
param location string = resourceGroup().location

@description('Environment name: dev, stage, or prod.')
@allowed(['dev', 'stage', 'prod'])
param environment string = 'dev'

@description('Container image for the Ecosphere API. Build with: az acr build -f src/api/Dockerfile src/api')
param apiImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('Memory store backend: memory (local, ephemeral) or cosmos.')
@allowed(['memory', 'cosmos'])
param memoryStore string = 'memory'

@description('Allow public network access to data services. Set false when private endpoints are added.')
param allowPublicDataAccess bool = true

@description('Deploy a VNet, private DNS zones, and private endpoints for Cosmos DB, Key Vault, Storage, and Foundry.')
param deployPrivateNetwork bool = false

@description('Answer step: auto (Foundry model when configured, else deterministic), model, or deterministic.')
@allowed(['auto', 'model', 'deterministic'])
param answerMode string = 'auto'

@description('Storage SKU. Prod uses geo-redundant storage.')
param storageSku string = environment == 'prod' ? 'Standard_GZRS' : 'Standard_LRS'

@description('Minimum API replicas. 0 means scale to zero.')
param apiMinReplicas int = 0

@description('Maximum API replicas.')
param apiMaxReplicas int = 5

@description('Foundry chat model deployment.')
param chatModelName string = 'gpt-4o-mini'
param chatModelVersion string = '2024-07-18'
param chatModelCapacity int = 10

param tags object = {
  project: 'ecosphere'
  environment: environment
  owner: 'ecosphere'
  managedBy: 'bicep'
  workload: 'ai-memory-service'
}

var suffix = uniqueString(resourceGroup().id)

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    name: '${name}-${suffix}'
    location: location
    tags: tags
  }
}

module identity 'modules/identity.bicep' = {
  name: 'identity'
  params: {
    name: '${name}-api-${suffix}'
    location: location
    tags: tags
  }
}

module keyvault 'modules/keyvault.bicep' = {
  name: 'keyvault'
  params: {
    name: '${name}-${suffix}'
    location: location
    tags: tags
    allowPublicNetworkAccess: allowPublicDataAccess
  }
}

module storage 'modules/storage.bicep' = {
  name: 'storage'
  params: {
    name: '${name}${suffix}'
    location: location
    tags: tags
    sku: storageSku
    allowPublicNetworkAccess: allowPublicDataAccess
  }
}

module cosmos 'modules/cosmos.bicep' = {
  name: 'cosmos'
  params: {
    name: '${name}-${suffix}'
    location: location
    tags: tags
    databaseName: 'ecosphere'
    containerName: 'memory'
    allowPublicNetworkAccess: allowPublicDataAccess
    principalId: identity.outputs.principalId
  }
}

module foundry 'modules/foundry.bicep' = {
  name: 'foundry'
  params: {
    name: '${name}-${suffix}'
    location: location
    tags: tags
    projectName: 'ecosphere'
    allowPublicNetworkAccess: allowPublicDataAccess
    chatModelName: chatModelName
    chatModelVersion: chatModelVersion
    chatModelCapacity: chatModelCapacity
  }
}

module api 'modules/api.bicep' = {
  name: 'api'
  params: {
    name: '${name}-api-${suffix}'
    location: location
    tags: tags
    image: apiImage
    identityId: identity.outputs.id
    identityClientId: identity.outputs.clientId
    memoryStore: memoryStore
    cosmosEndpoint: cosmos.outputs.endpoint
    cosmosDatabase: cosmos.outputs.databaseName
    cosmosContainer: cosmos.outputs.containerName
    appInsightsConnectionString: monitoring.outputs.connectionString
    foundryEndpoint: foundry.outputs.endpoint
    foundryDeployment: chatModelName
    answerMode: answerMode
    minReplicas: apiMinReplicas
    maxReplicas: apiMaxReplicas
  }
}

module rbac 'modules/rbac.bicep' = {
  name: 'rbac'
  params: {
    principalId: identity.outputs.principalId
    keyVaultName: keyvault.outputs.name
    cosmosName: cosmos.outputs.name
    storageName: storage.outputs.name
    foundryName: foundry.outputs.name
  }
}

module network 'modules/network.bicep' = if (deployPrivateNetwork) {
  name: 'network'
  params: {
    name: name
    location: location
    tags: tags
    cosmosName: cosmos.outputs.name
    keyVaultName: keyvault.outputs.name
    storageName: storage.outputs.name
    foundryName: foundry.outputs.name
  }
}

output apiUrl string = api.outputs.url
output foundryEndpoint string = foundry.outputs.endpoint
output foundryProjectName string = foundry.outputs.projectName
output cosmosEndpoint string = cosmos.outputs.endpoint
output storageName string = storage.outputs.name
output keyVaultName string = keyvault.outputs.name
output logAnalyticsName string = monitoring.outputs.logAnalyticsName
