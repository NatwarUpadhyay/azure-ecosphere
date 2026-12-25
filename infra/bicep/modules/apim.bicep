// Azure API Management AI gateway in front of the memory API.
// Inbound policy:
// - rate limit and daily quota per subscription key
// - optional Entra ID JWT validation (validate-jwt)
// - tenant and user headers come from token claims, never from the client
// Backend: the Container Apps URL of the memory API.
// The policy is a template: a live call through APIM is not verified in this build.

param name string
param location string
param tags object
@description('Backend URL of the memory API, for example https://ecosphere-api.azurecontainerapps.io')
param apiUrl string
param publisherEmail string = 'ops@example.com'
param publisherName string = 'Ecosphere'
@allowed(['Consumption', 'Developer', 'Basic', 'Standard', 'Premium'])
param skuName string = 'Consumption'
@description('Entra ID tenant for JWT validation. Empty skips JWT checks.')
param entraTenantId string = ''
@description('Expected JWT audience (the API app client ID or Application ID URI).')
param entraAudience string = ''
param callsPerMinute int = 60
param callsPerDay int = 20000

var useJwt = entraTenantId != '' && entraAudience != ''
var jwksUrl = '${environment().authentication.loginEndpoint}${entraTenantId}/v2.0/.well-known/openid-configuration'

var jwtPolicy = useJwt
  ? [
      '<validate-jwt header-name="Authorization" failed-validation-httpcode="401" failed-validation-error-message="Invalid or missing token">'
      '  <openid-config url="${jwksUrl}" />'
      '  <audiences>'
      '    <audience>${entraAudience}</audience>'
      '  </audiences>'
      '</validate-jwt>'
    ]
  : []

// Claims become identity headers. Delete client-supplied values first so a
// caller cannot spoof another tenant or user.
var claimHeaders = useJwt
  ? [
      '<set-header name="X-Ecosphere-Tenant" exists-action="delete" />'
      '<set-header name="X-Ecosphere-User" exists-action="delete" />'
      '<set-header name="X-Ecosphere-Tenant" exists-action="override">'
      '  <value>@(context.User.Claims.FirstOrDefault(c => c.Key == "tid")?.Value ?? context.Subscription?.Id ?? "anonymous")</value>'
      '</set-header>'
      '<set-header name="X-Ecosphere-User" exists-action="override">'
      '  <value>@(context.User.Claims.FirstOrDefault(c => c.Key == "oid")?.Value ?? "unknown")</value>'
      '</set-header>'
    ]
  : []

var policyXml = join(
  concat(
    [
      '<policies>'
      '  <inbound>'
      '    <base />'
      '    <rate-limit-by-key calls="${callsPerMinute}" renewal-period="60" counter-key="@(context.Subscription.Id)" />'
      '    <quota-by-key calls="${callsPerDay}" renewal-period="86400" counter-key="@(context.Subscription.Id)" />'
    ],
    jwtPolicy,
    claimHeaders,
    [
      '  </inbound>'
      '  <backend>'
      '    <base />'
      '  </backend>'
      '  <outbound>'
      '    <base />'
      '    <set-header name="X-Powered-By" exists-action="delete" />'
      '  </outbound>'
      '  <on-error>'
      '    <base />'
      '  </on-error>'
      '</policies>'
    ]
  ),
  '\n'
)

var operations = [
  { name: 'turn', method: 'POST', template: 'memory/turn', display: 'POST memory/turn' }
  { name: 'remember', method: 'POST', template: 'memory/remember', display: 'POST memory/remember' }
  { name: 'recall', method: 'POST', template: 'memory/recall', display: 'POST memory/recall' }
  { name: 'forget', method: 'POST', template: 'memory/forget', display: 'POST memory/forget' }
  { name: 'items', method: 'GET', template: 'memory/items', display: 'GET memory/items' }
  { name: 'audit', method: 'GET', template: 'memory/audit', display: 'GET memory/audit' }
  { name: 'export', method: 'GET', template: 'memory/export', display: 'GET memory/export' }
  { name: 'consolidate', method: 'POST', template: 'memory/consolidate', display: 'POST memory/consolidate' }
  { name: 'review', method: 'POST', template: 'memory/review', display: 'POST memory/review' }
  { name: 'knowledge', method: 'POST', template: 'knowledge/query', display: 'POST knowledge/query' }
  { name: 'usage', method: 'GET', template: 'usage', display: 'GET usage' }
  { name: 'evals', method: 'POST', template: 'evals/run', display: 'POST evals/run' }
]

resource service 'Microsoft.ApiManagement/service@2023-05-01-preview' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
    capacity: skuName == 'Consumption' ? 0 : 1
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: publisherName
  }
}

resource api 'Microsoft.ApiManagement/service/apis@2023-05-01-preview' = {
  parent: service
  name: 'ecosphere-memory'
  properties: {
    displayName: 'Ecosphere Memory API'
    description: 'Governed memory, knowledge, and evaluation endpoints for AI agents.'
    path: 'v1'
    protocols: [
      'https'
    ]
    subscriptionRequired: true
    serviceUrl: apiUrl
    apiRevision: '1'
  }
}

resource operation 'Microsoft.ApiManagement/service/apis/operations@2023-05-01-preview' = [
  for op in operations: {
    parent: api
    name: op.name
    properties: {
      displayName: op.display
      method: op.method
      urlTemplate: op.template
      responses: [
        {
          statusCode: 200
          description: 'OK'
        }
        {
          statusCode: 400
          description: 'Bad request'
        }
        {
          statusCode: 401
          description: 'Unauthorized'
        }
        {
          statusCode: 429
          description: 'Quota or rate limit reached'
        }
      ]
    }
  }
]

resource policy 'Microsoft.ApiManagement/service/apis/policies@2022-08-01' = {
  parent: api
  name: 'policy'
  properties: {
    format: 'xml'
    value: policyXml
  }
}

output name string = service.name
output gatewayUrl string = 'https://${service.properties.gatewayUrl}'
output gatewayHost string = service.properties.gatewayUrl
