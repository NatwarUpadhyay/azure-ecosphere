// Azure Front Door Standard in front of the memory API with a health probe on
// /healthz. One origin is the primary API; pass secondaryHostName to add the
// API from a second region as a lower-priority origin.
// The template compiles; a live failover was not run in this build.

param name string
param tags object
@description('Primary API hostname (Container Apps fqdn, no scheme).')
param primaryHostName string
@description('Optional secondary API hostname in a second region. Empty keeps one origin.')
param secondaryHostName string = ''
param healthProbePath string = '/healthz'

var hasSecondary = secondaryHostName != ''

resource profile 'Microsoft.Cdn/profiles@2023-05-01' = {
  name: name
  location: 'global'
  tags: tags
  sku: {
    name: 'Standard_AzureFrontDoor'
  }
}

resource endpoint 'Microsoft.Cdn/profiles/afdEndpoints@2023-05-01' = {
  parent: profile
  name: 'ecosphere-api'
  location: 'global'
  tags: tags
  properties: {
    enabledState: 'Enabled'
  }
}

resource originGroup 'Microsoft.Cdn/profiles/originGroups@2023-05-01' = {
  parent: profile
  name: 'ecosphere-origins'
  properties: {
    loadBalancingSettings: {
      sampleSize: 4
      successfulSamplesRequired: 3
      additionalLatencyInMilliseconds: 50
    }
    healthProbeSettings: {
      probePath: healthProbePath
      probeRequestType: 'GET'
      probeProtocol: 'Https'
      probeIntervalInSeconds: 30
    }
    trafficRestorationTimeToHealedOrNewEndpointsInMinutes: 10
  }
}

resource primaryOrigin 'Microsoft.Cdn/profiles/originGroups/origins@2023-05-01' = {
  parent: originGroup
  name: 'primary'
  properties: {
    hostName: primaryHostName
    originHostHeader: primaryHostName
    httpPort: 80
    httpsPort: 443
    priority: 1
    weight: 1000
    enabledState: 'Enabled'
    enforceCertificateNameCheck: true
  }
}

resource secondaryOrigin 'Microsoft.Cdn/profiles/originGroups/origins@2023-05-01' = if (hasSecondary) {
  parent: originGroup
  name: 'secondary'
  properties: {
    hostName: secondaryHostName
    originHostHeader: secondaryHostName
    httpPort: 80
    httpsPort: 443
    priority: 2
    weight: 1000
    enabledState: 'Enabled'
    enforceCertificateNameCheck: true
  }
}

resource route 'Microsoft.Cdn/profiles/afdEndpoints/routes@2023-05-01' = {
  parent: endpoint
  name: 'default'
  properties: {
    originGroup: {
      id: originGroup.id
    }
    forwardingProtocol: 'HttpsOnly'
    httpsRedirect: 'Enabled'
    patternsToMatch: [
      '/*'
    ]
    supportedProtocols: [
      'Https'
    ]
  }
}

output profileName string = profile.name
output endpointHostName string = endpoint.properties.hostName
output url string = 'https://${endpoint.properties.hostName}'
output originCount int = hasSecondary ? 2 : 1
