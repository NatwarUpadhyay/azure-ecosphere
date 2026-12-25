// Private network for data services: one VNet, a private endpoint subnet, four
// private DNS zones, and private endpoints for Cosmos DB, Key Vault, Storage,
// and Microsoft Foundry. Set deployPrivateNetwork = true and
// allowPublicDataAccess = false in stage/prod.
//
// Container Apps reaches these services from its managed environment. Attach
// the VNet by adding a workload profiles environment with vnetConfiguration
// (see docs/network.md for the steps and DNS notes).

param name string
param location string
param tags object
param vnetAddressPrefix string = '10.42.0.0/16'
param subnetPrefix string = '10.42.1.0/24'
param cosmosName string
param keyVaultName string
param storageName string
param foundryName string

resource vnet 'Microsoft.Network/virtualNetworks@2023-11-01' = {
  name: '${name}-vnet'
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [
        vnetAddressPrefix
      ]
    }
    subnets: [
      {
        name: 'private-endpoints'
        properties: {
          addressPrefix: subnetPrefix
          privateEndpointNetworkPolicies: 'Disabled'
        }
      }
    ]
  }
}

resource endpointSubnet 'Microsoft.Network/virtualNetworks/subnets@2023-11-01' existing = {
  parent: vnet
  name: 'private-endpoints'
}

// --- Private DNS zones ------------------------------------------------------

var zones = [
  {
    key: 'cosmos'
    zone: 'privatelink.documents.azure.com'
  }
  {
    key: 'keyvault'
    zone: 'privatelink.vaultcore.azure.net'
  }
  {
    key: 'blob'
    zone: 'privatelink.blob.core.windows.net'
  }
  {
    key: 'foundry'
    zone: 'privatelink.services.ai.azure.com'
  }
]

resource dnsZones 'Microsoft.Network/privateDnsZones@2020-06-01' = [
  for zone in zones: {
    name: zone.zone
    location: 'global'
    tags: tags
  }
]

resource dnsLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = [
  for (zone, i) in zones: {
    parent: dnsZones[i]
    name: '${name}-vnet-link'
    location: 'global'
    tags: tags
    properties: {
      registrationEnabled: false
      virtualNetwork: {
        id: vnet.id
      }
    }
  }
]

// --- Target resources -------------------------------------------------------

resource cosmos 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' existing = {
  name: cosmosName
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageName
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: foundryName
}

// --- Private endpoints ------------------------------------------------------

resource cosmosEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: '${name}-cosmos-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: endpointSubnet.id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-cosmos-connection'
        properties: {
          privateLinkServiceId: cosmos.id
          groupIds: [
            'Sql'
          ]
        }
      }
    ]
  }
}

resource keyVaultEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: '${name}-keyvault-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: endpointSubnet.id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-keyvault-connection'
        properties: {
          privateLinkServiceId: keyVault.id
          groupIds: [
            'vault'
          ]
        }
      }
    ]
  }
}

resource blobEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: '${name}-blob-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: endpointSubnet.id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-blob-connection'
        properties: {
          privateLinkServiceId: storage.id
          groupIds: [
            'blob'
          ]
        }
      }
    ]
  }
}

resource foundryEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: '${name}-foundry-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: endpointSubnet.id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-foundry-connection'
        properties: {
          privateLinkServiceId: foundry.id
          groupIds: [
            'account'
          ]
        }
      }
    ]
  }
}

resource cosmosZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: cosmosEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'cosmos'
        properties: {
          privateDnsZoneId: dnsZones[0].id
        }
      }
    ]
  }
  dependsOn: [
    dnsLinks
  ]
}

resource keyVaultZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: keyVaultEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'keyvault'
        properties: {
          privateDnsZoneId: dnsZones[1].id
        }
      }
    ]
  }
  dependsOn: [
    dnsLinks
  ]
}

resource blobZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: blobEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'blob'
        properties: {
          privateDnsZoneId: dnsZones[2].id
        }
      }
    ]
  }
  dependsOn: [
    dnsLinks
  ]
}

resource foundryZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: foundryEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'foundry'
        properties: {
          privateDnsZoneId: dnsZones[3].id
        }
      }
    ]
  }
  dependsOn: [
    dnsLinks
  ]
}

output vnetId string = vnet.id
output subnetId string = endpointSubnet.id
