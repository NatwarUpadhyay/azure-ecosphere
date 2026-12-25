// Cosmos DB (NoSQL) for durable memory items.
// Container contract: partition key /tenant_id, item id = memory id.
// Vector index policy on /content_vector (1536 dimensions, cosine) backs
// semantic recall; the field stays null until an embedding step fills it.
// The registered API identity gets the Cosmos DB Built-in Data Contributor
// data-plane role, so the API reads and writes with the managed identity.
// Serverless is the default. Set secondaryLocation to add a second region:
// that switches the account to provisioned autoscale throughput (serverless
// accounts are single-region).

param name string
param location string
param tags object
param databaseName string = 'ecosphere'
param containerName string = 'memory'
param allowPublicNetworkAccess bool = true
@description('Principal id of the API managed identity. Empty skips the data-plane role.')
param principalId string = ''
@description('Embedding dimensions for /content_vector. Default 1536 (text-embedding-3-small).')
param vectorDimensions int = 1536
@description('Second Azure region for a multi-region account. Empty keeps one region (serverless).')
param secondaryLocation string = ''
@description('Autoscale max RU/s for the container when a second region is set.')
param autoscaleMaxThroughput int = 4000

var multiRegion = secondaryLocation != ''
var accountLocations = concat(
  [
    {
      locationName: location
      failoverPriority: 0
    }
  ],
  multiRegion
    ? [
        {
          locationName: secondaryLocation
          failoverPriority: 1
        }
      ]
    : []
)

// Cosmos DB Built-in Data Contributor (data-plane role definition).
var cosmosDataContributorRole = '00000000-0000-0000-0000-000000000002'

resource account 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: name
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    capabilities: multiRegion
      ? []
      : [
          {
            name: 'EnableServerless'
          }
        ]
    locations: accountLocations
    disableLocalAuth: true
    publicNetworkAccess: allowPublicNetworkAccess ? 'Enabled' : 'Disabled'
    minimalTlsVersion: 'Tls12'
  }
}

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-11-15' = {
  parent: account
  name: databaseName
  properties: {
    resource: {
      id: databaseName
    }
  }
}

resource container 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: containerName
  properties: {
    resource: {
      id: containerName
      partitionKey: {
        paths: [
          '/tenant_id'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
        vectorIndexes: [
          {
            path: '/content_vector'
            type: 'quantizedFlat'
          }
        ]
      }
      vectorEmbeddingPolicy: {
        vectorEmbeddings: [
          {
            path: '/content_vector'
            dataType: 'float32'
            dimensions: vectorDimensions
            distanceFunction: 'cosine'
          }
        ]
      }
    }
    options: multiRegion
      ? {
          autoscaleSettings: {
            maxThroughput: autoscaleMaxThroughput
          }
        }
      : null
  }
}

resource dataPlaneRole 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (principalId != '') {
  parent: account
  name: guid(account.id, principalId, cosmosDataContributorRole)
  properties: {
    roleDefinitionId: '${account.id}/sqlRoleDefinitions/${cosmosDataContributorRole}'
    principalId: principalId
    scope: account.id
  }
}

output name string = account.name
output endpoint string = account.properties.documentEndpoint
output databaseName string = database.name
output containerName string = container.name
output dataPlaneRoleId string = principalId != '' ? dataPlaneRole.id : ''
output multiRegion bool = multiRegion
