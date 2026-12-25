// Private network: one VNet with a private-endpoint subnet, a Container Apps
// infrastructure subnet (delegated to Microsoft.App/environments), private DNS
// zones, and private endpoints for Cosmos DB, Key Vault, Storage, Microsoft
// Foundry, and (when enabled) Azure AI Search.
// Set deployPrivateNetwork = true and allowPublicDataAccess = false in stage/prod.
// main.bicep passes acaSubnetId to api.bicep, so the Container Apps environment
// joins this VNet with the workload-profiles plan.

param name string
param location string
param tags object
param vnetAddressPrefix string = '10.42.0.0/16'
param subnetPrefix string = '10.42.1.0/24'
param acaSubnetPrefix string = '10.42.2.0/23'
param cosmosName string
param keyVaultName string
param storageName string
param foundryName string
@description('Azure AI Search service name. Empty skips the search private endpoint.')
param searchName string = ''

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
      {
        name: 'container-apps'
        properties: {
          addressPrefix: acaSubnetPrefix
          privateEndpointNetworkPolicies: 'Disabled'
          delegations: [
            {
              name: 'Microsoft.App/environments'
              properties: {
                serviceName: 'Microsoft.App/environments'
              }
            }
          ]
        }
      }
    ]
  }
}

resource endpointSubnet 'Microsoft.Network/virtualNetworks/subnets@2023-11-01' existing = {
  parent: vnet
  name: 'private-endpoints'
}

resource acaSubnet 'Microsoft.Network/virtualNetworks/subnets@2023-11-01' existing = {
  parent: vnet
  name: 'container-apps'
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
  {
    key: 'search'
    zone: 'privatelink.search.windows.net'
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

resource search 'Microsoft.Search/searchServices@2023-11-01' existing = if (searchName != '') {
  name: searchName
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

resource searchEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = if (searchName != '') {
  name: '${name}-search-pe'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: endpointSubnet.id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-search-connection'
        properties: {
          privateLinkServiceId: search.id
          groupIds: [
            'searchService'
          ]
        }
      }
    ]
  }
}

resource searchZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = if (searchName != '') {
  parent: searchEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'search'
        properties: {
          privateDnsZoneId: dnsZones[4].id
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
output acaSubnetId string = acaSubnet.id
