// Resource-group-scoped assignment of the Ecosphere policy baseline.
// Deployed by baseline.bicep (subscription scope); keep the parameter list in sync.

targetScope = 'resourceGroup'

param location string = resourceGroup().location
param policyDefinitionId string
param allowedLocations array
param auditPublicNetwork bool = true
@allowed(['Audit', 'Deny', 'Disabled'])
param policyEffect string = 'Audit'

resource baselineAssignment 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'ecosphere-baseline'
  location: location
  properties: {
    displayName: 'Ecosphere baseline (resource group)'
    description: 'Locations, required tags, and public network access audit for Ecosphere resources.'
    policyDefinitionId: policyDefinitionId
    enforcementMode: 'Default'
    parameters: {
      allowedLocations: {
        value: allowedLocations
      }
      requiredTags: {
        value: [
          'project'
          'environment'
          'owner'
          'managedBy'
          'workload'
        ]
      }
      auditPublicNetwork: {
        value: auditPublicNetwork
      }
      effect: {
        value: policyEffect
      }
    }
  }
}

output id string = baselineAssignment.id
