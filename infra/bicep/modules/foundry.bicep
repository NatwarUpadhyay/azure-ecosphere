// Microsoft Foundry: AIServices account + project + chat model deployment.
// Phase 2 adds the Foundry Agent Service standard setup (BYO Cosmos DB, Storage,
// AI Search state store) and the Foundry IQ knowledge base on Azure AI Search.

param name string
param location string
param tags object
param projectName string = 'ecosphere'
param allowPublicNetworkAccess bool = true
param chatModelName string = 'gpt-4o-mini'
param chatModelVersion string = '2024-07-18'
param chatModelCapacity int = 10

resource account 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'AIServices'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: name
    allowProjectManagement: true
    publicNetworkAccess: allowPublicNetworkAccess ? 'Enabled' : 'Disabled'
    disableLocalAuth: true
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: account
  name: projectName
  location: location
  tags: tags
  properties: {
    displayName: 'Ecosphere'
    description: 'Memory and agent harness workspace'
  }
}

resource chatDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: chatModelName
  sku: {
    name: 'GlobalStandard'
    capacity: chatModelCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: chatModelName
      version: chatModelVersion
    }
  }
}

output name string = account.name
output endpoint string = account.properties.endpoint
output projectName string = project.name
