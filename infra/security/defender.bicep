// Microsoft Defender for Cloud plans for one subscription (subscription scope).
// Defender plans are billed per resource or per token; turn off any plan you do
// not want. Pay special attention to storage malware scanning extensions and to
// Defender for AI Services, which is billed per 1,000 tokens.
//
// Deploy with:
//   az deployment sub create --location <region> --template-file infra/security/defender.bicep
//
// Plan names follow Microsoft.Security/pricings (az security pricing create -n):
// CloudPosture, Containers, CosmosDbs, KeyVaults, StorageAccounts, AI.
// The template compiles; no live assignment was run from this build.

targetScope = 'subscription'

@description('Enable Defender CSPM (CloudPosture).')
param enableCloudPosture bool = true
@description('Enable Defender for Containers (Container Apps images and runtime).')
param enableContainers bool = true
@description('Enable Defender for Azure Cosmos DB.')
param enableCosmosDb bool = true
@description('Enable Defender for Key Vault.')
param enableKeyVault bool = true
@description('Enable Defender for Storage with the DefenderForStorageV2 sub plan.')
param enableStorage bool = true
@description('Enable Defender for AI Services (billed per 1,000 tokens).')
param enableAiServices bool = true

var standard = 'Standard'

resource cloudPosture 'Microsoft.Security/pricings@2024-01-01' = if (enableCloudPosture) {
  name: 'CloudPosture'
  properties: {
    pricingTier: standard
  }
}

resource containers 'Microsoft.Security/pricings@2024-01-01' = if (enableContainers) {
  name: 'Containers'
  properties: {
    pricingTier: standard
  }
}

resource cosmosDb 'Microsoft.Security/pricings@2024-01-01' = if (enableCosmosDb) {
  name: 'CosmosDbs'
  properties: {
    pricingTier: standard
  }
}

resource keyVault 'Microsoft.Security/pricings@2024-01-01' = if (enableKeyVault) {
  name: 'KeyVaults'
  properties: {
    pricingTier: standard
  }
}

resource storage 'Microsoft.Security/pricings@2024-01-01' = if (enableStorage) {
  name: 'StorageAccounts'
  properties: {
    pricingTier: standard
    subPlan: 'DefenderForStorageV2'
  }
}

resource aiServices 'Microsoft.Security/pricings@2024-01-01' = if (enableAiServices) {
  name: 'AI'
  properties: {
    pricingTier: standard
  }
}

output enabledPlans array = concat(
  enableCloudPosture ? ['CloudPosture'] : [],
  enableContainers ? ['Containers'] : [],
  enableCosmosDb ? ['CosmosDbs'] : [],
  enableKeyVault ? ['KeyVaults'] : [],
  enableStorage ? ['StorageAccounts'] : [],
  enableAiServices ? ['AI'] : []
)
