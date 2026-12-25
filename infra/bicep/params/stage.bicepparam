using '../main.bicep'

// Stage environment: Cosmos DB store, private network, API Management
// gateway with JWT validation. Fill in the Entra values before deploy.
param name = 'ecosphere'
param environment = 'stage'
param memoryStore = 'cosmos'
param allowPublicDataAccess = false
param deployPrivateNetwork = true
param answerMode = 'auto'
param embeddingMode = 'auto'
param storageSku = 'Standard_LRS'
param apiMinReplicas = 1
param apiMaxReplicas = 5
param deploySearch = true
param searchSku = 'basic'
param deployApiManagement = true
param apimSku = 'Consumption'
param apimPublisherEmail = 'ops@example.com'
param apimPublisherName = 'Ecosphere'
// param entraTenantId = '<tenant-guid>'
// param entraAudience = 'api://<app-id>'
