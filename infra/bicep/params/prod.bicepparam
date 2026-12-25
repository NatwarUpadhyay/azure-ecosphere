using '../main.bicep'

// Prod environment: Cosmos DB store, private network, API Management gateway,
// geo-redundant storage, at least one warm API replica. Fill in the Entra
// values before deploy.
param name = 'ecosphere'
param environment = 'prod'
param memoryStore = 'cosmos'
param allowPublicDataAccess = false
param deployPrivateNetwork = true
param answerMode = 'auto'
param embeddingMode = 'auto'
param storageSku = 'Standard_GZRS'
param apiMinReplicas = 2
param apiMaxReplicas = 10
param deploySearch = true
param searchSku = 'standard'
param deployApiManagement = true
param apimSku = 'Standard'
param apimPublisherEmail = 'ops@example.com'
param apimPublisherName = 'Ecosphere'
// param entraTenantId = '<tenant-guid>'
// param entraAudience = 'api://<app-id>'
