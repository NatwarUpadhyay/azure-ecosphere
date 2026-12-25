// Memory API on Azure Container Apps. Zone-redundant environment, scale to zero.
// Uses the user-assigned managed identity for Cosmos DB, Key Vault, Storage.

param name string
param location string
param tags object
param image string
param identityId string
param identityClientId string
@allowed(['memory', 'cosmos'])
param memoryStore string = 'memory'
param cosmosEndpoint string = ''
param cosmosDatabase string = 'ecosphere'
param cosmosContainer string = 'memory'
param appInsightsConnectionString string = ''
param foundryEndpoint string = ''
param foundryDeployment string = 'gpt-4o-mini'
@allowed(['auto', 'model', 'deterministic'])
param answerMode string = 'auto'
param minReplicas int = 0
param maxReplicas int = 5

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${name}-env'
  location: location
  tags: tags
  properties: {}
}

resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: name
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identityId}': {}
    }
  }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8000
        allowInsecure: false
        transport: 'auto'
      }
    }
    template: {
      containers: [
        {
          name: 'api'
          image: image
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'ECOSPHERE_STORE'
              value: memoryStore
            }
            {
              name: 'ECOSPHERE_COSMOS_ENDPOINT'
              value: cosmosEndpoint
            }
            {
              name: 'ECOSPHERE_COSMOS_DATABASE'
              value: cosmosDatabase
            }
            {
              name: 'ECOSPHERE_COSMOS_CONTAINER'
              value: cosmosContainer
            }
            {
              name: 'ECOSPHERE_ANSWER_MODE'
              value: answerMode
            }
            {
              name: 'ECOSPHERE_FOUNDRY_ENDPOINT'
              value: foundryEndpoint
            }
            {
              name: 'ECOSPHERE_FOUNDRY_DEPLOYMENT'
              value: foundryDeployment
            }
            {
              name: 'AZURE_CLIENT_ID'
              value: identityClientId
            }
            {
              name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
              value: appInsightsConnectionString
            }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
      }
    }
  }
}

output id string = apiApp.id
output fqdn string = apiApp.properties.configuration.ingress.fqdn
output url string = 'https://${apiApp.properties.configuration.ingress.fqdn}'
