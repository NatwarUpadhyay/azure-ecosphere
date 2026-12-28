// Ecosphere — main deployment (resource group scope)
// Deploys: monitoring, identity, Key Vault, Storage, Cosmos DB, Foundry
// (account + project + chat model + embedding model), optional Azure AI Search,
// the memory API on Container Apps, RBAC, optional private network (with the
// Container Apps VNet integration), and optional API Management gateway.
// The agent definition lives in agents/knowledge-agent; the policy baseline is
// the separate subscription-scope template infra/policy/baseline.bicep.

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

@description('Deploy a VNet, private DNS zones, private endpoints, and attach Container Apps to the VNet.')
param deployPrivateNetwork bool = false

@description('Answer step: auto (Foundry model when configured, else deterministic), model, or deterministic.')
@allowed(['auto', 'model', 'deterministic'])
param answerMode string = 'auto'

@description('Embedding step: auto (Foundry embeddings when configured), model, or off.')
@allowed(['auto', 'model', 'off'])
param embeddingMode string = 'auto'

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

@description('Foundry embedding model deployment (1536 dimensions).')
param embeddingModelName string = 'text-embedding-3-small'
param embeddingModelVersion string = '1'
param embeddingModelCapacity int = 10

@description('Deploy Azure AI Search for knowledge retrieval (the Foundry IQ search base).')
param deploySearch bool = true

@description('Azure AI Search SKU. Free is fine for a demo; use basic or higher for private endpoints.')
@allowed(['free', 'basic', 'standard'])
param searchSku string = 'free'

@description('Knowledge index name (create it after deploy, see docs/foundry-agent.md).')
param knowledgeIndex string = 'ecosphere-policies'

@description('Deploy API Management as the AI gateway in front of the memory API.')
param deployApiManagement bool = false

@description('API Management SKU. Consumption is serverless; Developer and above support VNet injection.')
@allowed(['Consumption', 'Developer', 'Basic', 'Standard', 'Premium'])
param apimSku string = 'Consumption'
param apimPublisherEmail string = 'ops@example.com'
param apimPublisherName string = 'Ecosphere'

@description('Entra ID tenant for API Management JWT validation. Empty skips JWT checks.')
param entraTenantId string = ''

@description('Expected JWT audience for API Management (API app client ID or Application ID URI).')
param entraAudience string = ''

@description('Second Azure region for Cosmos DB. Setting it switches Cosmos from serverless to provisioned autoscale (multi-region).')
param secondaryLocation string = ''

@description('Deploy Azure Front Door Standard in front of the memory API with a /healthz health probe.')
param deployFrontDoor bool = false

@description('Hostname of the memory API deployed in a second region (for Front Door failover). Empty keeps one origin.')
param secondaryApiHostName string = ''

@description('Shared secret for POST /v1/admin/purge. Empty disables the admin purge endpoint.')
@secure()
param adminToken string = ''

@description('Deploy a scheduled Container Apps Job that calls POST /v1/admin/purge. Needs adminToken. Not verified against a live subscription yet.')
param deployPurgeJob bool = false

@description('Cron expression (UTC) for the purge job. Default is daily at 03:00 UTC.')
param purgeSchedule string = '0 3 * * *'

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
    secondaryLocation: secondaryLocation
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
    embeddingModelName: embeddingModelName
    embeddingModelVersion: embeddingModelVersion
    embeddingModelCapacity: embeddingModelCapacity
  }
}

module search 'modules/search.bicep' = if (deploySearch) {
  name: 'search'
  params: {
    name: '${name}search${suffix}'
    location: location
    tags: tags
    skuName: searchSku
    allowPublicNetworkAccess: allowPublicDataAccess
    principalId: identity.outputs.principalId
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
    searchName: deploySearch ? search!.outputs.name : ''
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
    embeddingMode: embeddingMode
    foundryEmbeddingDeployment: foundry.outputs.embeddingDeployment
    knowledgeEndpoint: deploySearch ? search!.outputs.endpoint : ''
    knowledgeIndex: knowledgeIndex
    adminToken: adminToken
    subnetId: deployPrivateNetwork ? network!.outputs.acaSubnetId : ''
    minReplicas: apiMinReplicas
    maxReplicas: apiMaxReplicas
    deployPurgeJob: deployPurgeJob
    purgeSchedule: purgeSchedule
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

module frontDoor 'modules/frontdoor.bicep' = if (deployFrontDoor) {
  name: 'frontdoor'
  params: {
    name: '${name}-afd-${take(suffix, 6)}'
    tags: tags
    primaryHostName: api.outputs.fqdn
    secondaryHostName: secondaryApiHostName
  }
}

module apim 'modules/apim.bicep' = if (deployApiManagement) {
  name: 'apim'
  params: {
    name: '${name}-apim-${take(suffix, 6)}'
    location: location
    tags: tags
    apiUrl: api.outputs.url
    publisherEmail: apimPublisherEmail
    publisherName: apimPublisherName
    skuName: apimSku
    entraTenantId: entraTenantId
    entraAudience: entraAudience
  }
}

output apiUrl string = api.outputs.url
output apiVnetIntegrated bool = api.outputs.vnetIntegrated
output foundryEndpoint string = foundry.outputs.endpoint
output foundryProjectName string = foundry.outputs.projectName
output embeddingDeployment string = foundry.outputs.embeddingDeployment
output cosmosEndpoint string = cosmos.outputs.endpoint
output storageName string = storage.outputs.name
output keyVaultName string = keyvault.outputs.name
output logAnalyticsName string = monitoring.outputs.logAnalyticsName
output searchEndpoint string = deploySearch ? search!.outputs.endpoint : ''
output apiManagementUrl string = deployApiManagement ? apim!.outputs.gatewayUrl : ''
output frontDoorUrl string = deployFrontDoor ? frontDoor!.outputs.url : ''
output cosmosMultiRegion bool = cosmos.outputs.multiRegion
