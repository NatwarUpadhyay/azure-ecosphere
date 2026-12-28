// Memory API on Azure Container Apps. Zone-redundant environment, scale to zero.
// Uses the user-assigned managed identity for Cosmos DB, Key Vault, Storage,
// Foundry, and Azure AI Search.
// Pass subnetId to join the private VNet: the environment then uses the
// workload-profiles plan with VNet integration (internal ingress stays public
// so the console is reachable; put API Management in front for production).

param name string
param location string
param tags object
@description('Container image for the Ecosphere API. Build with: az acr build -f src/api/Dockerfile src/api')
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
@allowed(['auto', 'model', 'off'])
param embeddingMode string = 'auto'
param foundryEmbeddingDeployment string = 'text-embedding-3-small'
param knowledgeEndpoint string = ''
param knowledgeIndex string = 'ecosphere-policies'
@secure()
param adminToken string = ''
param subnetId string = ''
param minReplicas int = 0
param maxReplicas int = 5
@description('Deploy a scheduled Container Apps Job that calls POST /v1/admin/purge. Needs adminToken.')
param deployPurgeJob bool = false
@description('Cron expression (UTC) for the purge job. Default is daily at 03:00 UTC.')
param purgeSchedule string = '0 3 * * *'

var useVnet = subnetId != ''

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${name}-env'
  location: location
  tags: tags
  properties: useVnet
    ? {
        vnetConfiguration: {
          infrastructureSubnetId: subnetId
          internal: false
        }
        workloadProfiles: [
          {
            name: 'Consumption'
            workloadProfileType: 'Consumption'
          }
        ]
      }
    : {}
}

var baseEnv = [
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
    name: 'ECOSPHERE_EMBEDDING_MODE'
    value: embeddingMode
  }
  {
    name: 'ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT'
    value: foundryEmbeddingDeployment
  }
  {
    name: 'ECOSPHERE_EMBEDDING_DIMENSIONS'
    value: '1536'
  }
  {
    name: 'ECOSPHERE_KNOWLEDGE_ENDPOINT'
    value: knowledgeEndpoint
  }
  {
    name: 'ECOSPHERE_KNOWLEDGE_INDEX'
    value: knowledgeIndex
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

var adminEnv = adminToken != ''
  ? [
      {
        name: 'ECOSPHERE_ADMIN_TOKEN'
        secretRef: 'admin-token'
      }
    ]
  : []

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
    workloadProfileName: useVnet ? 'Consumption' : null
    configuration: {
      activeRevisionsMode: 'Single'
      secrets: adminToken != ''
        ? [
            {
              name: 'admin-token'
              value: adminToken
            }
          ]
        : []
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
          env: concat(baseEnv, adminEnv)
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
      }
    }
  }
}

// Optional scheduled purge job. It runs the same image as the API with the
// app.purge_job entry point, calls the API's own purge endpoint, and exits
// non-zero when the call fails so the job run is marked as failed.
// The job is only created when the admin token is set.
resource purgeJob 'Microsoft.App/jobs@2024-03-01' = if (deployPurgeJob && adminToken != '') {
  name: '${name}-purge'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identityId}': {}
    }
  }
  properties: {
    environmentId: env.id
    workloadProfileName: useVnet ? 'Consumption' : null
    configuration: {
      triggerType: 'Schedule'
      replicaTimeout: 300
      replicaRetryLimit: 3
      scheduleTriggerConfig: {
        cronExpression: purgeSchedule
        parallelism: 1
        replicaCompletionCount: 1
      }
      secrets: [
        {
          name: 'admin-token'
          value: adminToken
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'purge'
          image: image
          command: [
            'python'
            '-m'
            'app.purge_job'
          ]
          env: [
            {
              name: 'ECOSPHERE_API_URL'
              value: 'https://${apiApp.properties.configuration.ingress.fqdn}'
            }
            {
              name: 'ECOSPHERE_ADMIN_TOKEN'
              secretRef: 'admin-token'
            }
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
        }
      ]
    }
  }
}

output id string = apiApp.id
output fqdn string = apiApp.properties.configuration.ingress.fqdn
output url string = 'https://${apiApp.properties.configuration.ingress.fqdn}'
output vnetIntegrated bool = useVnet
output purgeJobName string = (deployPurgeJob && adminToken != '') ? purgeJob.name : ''
