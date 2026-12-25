// Azure AI Search for knowledge retrieval (the search base Foundry IQ uses).
// The API identity gets Search Index Data Reader, so /v1/knowledge/query and
// the harness knowledge step read the index with managed identity.
// Create the index and load policy documents after deploy (see docs/foundry-agent.md).

param name string
param location string
param tags object
@allowed(['free', 'basic', 'standard'])
param skuName string = 'basic'
param allowPublicNetworkAccess bool = true
@description('Principal id of the API managed identity. Empty skips the role assignment.')
param principalId string = ''

// Search Index Data Reader (data-plane role on the search service).
var searchIndexDataReader = '1407120a-92aa-4202-b7e9-c0e197c71c8f'

resource service 'Microsoft.Search/searchServices@2023-11-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    disableLocalAuth: true
    publicNetworkAccess: allowPublicNetworkAccess ? 'enabled' : 'disabled'
  }
}

resource readerAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (principalId != '') {
  name: guid(service.id, principalId, searchIndexDataReader)
  scope: service
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchIndexDataReader)
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}

output name string = service.name
output endpoint string = 'https://${service.name}.search.windows.net'
output roleAssignmentId string = principalId != '' ? readerAssignment.id : ''
