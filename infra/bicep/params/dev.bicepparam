using '../main.bicep'

// Development environment. Smallest SKUs, single region, public data access for
// simple local demos. Set memoryStore to 'cosmos' after the first deployment.
param name = 'ecosphere'
param environment = 'dev'
param memoryStore = 'memory'
param allowPublicDataAccess = true
param deployPrivateNetwork = false
param answerMode = 'auto'
param storageSku = 'Standard_LRS'
param apiMinReplicas = 0
param apiMaxReplicas = 2
