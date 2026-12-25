// Azure Policy baseline: custom policy definition (subscription scope) plus a
// resource-group-scoped assignment. No built-in policy IDs are used, so the
// baseline is explicit.
// Rules (effect-driven, default Audit; set policyEffect = 'Deny' to block):
// - allowed locations
// - required tags: project, environment, owner, managedBy, workload
// - Cosmos DB, Key Vault, Storage, Foundry, and Search should disable public
//   network access when auditPublicNetwork = true
//
// Deploy with:
//   az deployment sub create --location <region> --template-file infra/policy/baseline.bicep \
//     --parameters resourceGroupName=<rg> allowedLocations='["<region>"]'
//
// The template compiles; the assignment has not been tested against a live subscription.

targetScope = 'subscription'

@description('Resource group that receives the policy assignment.')
param resourceGroupName string
@description('Regions allowed for resources in the resource group.')
param allowedLocations array = [
  'eastus'
]
@allowed(['Audit', 'Deny', 'Disabled'])
param policyEffect string = 'Audit'
@description('Audit Cosmos DB, Key Vault, Storage, Foundry, and Search public network access.')
param auditPublicNetwork bool = true
param location string = deployment().location

var definitionName = 'ecosphere-baseline-${uniqueString(subscription().id, resourceGroupName)}'

resource group 'Microsoft.Resources/resourceGroups@2021-04-01' existing = {
  name: resourceGroupName
}

resource baselineDefinition 'Microsoft.Authorization/policyDefinitions@2021-06-01' = {
  name: definitionName
  properties: {
    displayName: 'Ecosphere baseline: locations, tags, and network exposure'
    description: 'Baseline for Ecosphere resource groups: allowed locations, required tags, and public network access audit for data and AI services.'
    mode: 'All'
    policyType: 'Custom'
    metadata: {
      category: 'Ecosphere'
      version: '1.0.0'
    }
    parameters: {
      allowedLocations: {
        type: 'Array'
        metadata: {
          displayName: 'Allowed locations'
        }
        defaultValue: allowedLocations
      }
      requiredTags: {
        type: 'Array'
        metadata: {
          displayName: 'Required tag names'
        }
        defaultValue: [
          'project'
          'environment'
          'owner'
          'managedBy'
          'workload'
        ]
      }
      auditPublicNetwork: {
        type: 'Boolean'
        metadata: {
          displayName: 'Audit public network access on data and AI services'
        }
        defaultValue: auditPublicNetwork
      }
      effect: {
        type: 'String'
        metadata: {
          displayName: 'Effect'
        }
        allowedValues: [
          'Audit'
          'Deny'
          'Disabled'
        ]
        defaultValue: policyEffect
      }
    }
    policyRule: {
      if: {
        anyOf: [
          {
            not: {
              field: 'location'
              in: '[parameters(\'allowedLocations\')]'
            }
          }
          {
            count: {
              value: '[parameters(\'requiredTags\')]'
              name: 'missingTag'
              where: {
                field: '[concat(\'tags[\', current(\'missingTag\'), \']\')]'
                exists: false
              }
            }
            greater: 0
          }
          {
            allOf: [
              {
                equals: '[parameters(\'auditPublicNetwork\')]'
                value: true
              }
              {
                anyOf: [
                  {
                    allOf: [
                      {
                        field: 'type'
                        equals: 'Microsoft.DocumentDB/databaseAccounts'
                      }
                      {
                        field: 'Microsoft.DocumentDB/databaseAccounts/publicNetworkAccess'
                        notEquals: 'Disabled'
                      }
                    ]
                  }
                  {
                    allOf: [
                      {
                        field: 'type'
                        equals: 'Microsoft.KeyVault/vaults'
                      }
                      {
                        field: 'Microsoft.KeyVault/vaults/publicNetworkAccess'
                        notEquals: 'Disabled'
                      }
                    ]
                  }
                  {
                    allOf: [
                      {
                        field: 'type'
                        equals: 'Microsoft.Storage/storageAccounts'
                      }
                      {
                        field: 'Microsoft.Storage/storageAccounts/publicNetworkAccess'
                        notEquals: 'Disabled'
                      }
                    ]
                  }
                  {
                    allOf: [
                      {
                        field: 'type'
                        equals: 'Microsoft.CognitiveServices/accounts'
                      }
                      {
                        field: 'Microsoft.CognitiveServices/accounts/publicNetworkAccess'
                        notEquals: 'Disabled'
                      }
                    ]
                  }
                  {
                    allOf: [
                      {
                        field: 'type'
                        equals: 'Microsoft.Search/searchServices'
                      }
                      {
                        field: 'Microsoft.Search/searchServices/publicNetworkAccess'
                        notEquals: 'disabled'
                      }
                    ]
                  }
                ]
              }
            ]
          }
        ]
      }
      then: {
        effect: '[parameters(\'effect\')]'
      }
    }
  }
}

module baselineAssignment 'assignment.bicep' = {
  name: 'ecosphere-baseline-assignment'
  scope: group
  params: {
    location: location
    policyDefinitionId: baselineDefinition.id
    allowedLocations: allowedLocations
    auditPublicNetwork: auditPublicNetwork
    policyEffect: policyEffect
  }
}

output policyDefinitionId string = baselineDefinition.id
output policyAssignmentId string = baselineAssignment.outputs.id
