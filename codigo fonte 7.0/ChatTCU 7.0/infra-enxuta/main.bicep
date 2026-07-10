// ============================================================================
//  ChatTCU - Infra ENXUTA (para subir o backend numa subscription própria)
//  - Sem private endpoints, sem locks, sem policies, sem VNet, sem APIM.
//  - Acesso PÚBLICO habilitado (protegido por chave/auth) para facilitar o
//    primeiro deploy fora do ambiente do TCU.
//  - Cria os 7 recursos essenciais e grava os segredos no Key Vault com os
//    MESMOS nomes que o backend (OpenAI-Azure-Service) espera ler.
//
//  Deploy no escopo de um RESOURCE GROUP (crie o RG antes com `az group create`).
// ============================================================================

targetScope = 'resourceGroup'

@description('Prefixo curto e único para nomear os recursos. Ex: chattcu (use minúsculas, sem espaços)')
@minLength(3)
@maxLength(12)
param baseName string = 'chattcu'

@description('Região dos recursos. Azure OpenAI tem boa disponibilidade em eastus/eastus2.')
param location string = 'eastus'

@description('Object ID (do Entra ID) do principal que RODA o backend e vai LER os segredos do Key Vault. Ex: sua própria conta (az ad signed-in-user show --query id -o tsv) ou a managed identity do container. Deixe vazio para não criar a role automaticamente.')
param backendPrincipalId string = ''

@description('Modelos Azure OpenAI a implantar. Ajuste os nomes/versões conforme sua cota na região.')
param openAiDeployments array = [
  {
    name: 'gpt-4o'
    modelName: 'gpt-4o'
    modelVersion: '2024-08-06'
    skuName: 'GlobalStandard'
    capacity: 30
  }
  {
    name: 'text-embedding-3-large'
    modelName: 'text-embedding-3-large'
    modelVersion: '1'
    skuName: 'Standard'
    capacity: 30
  }
]

// Sufixo determinístico para garantir nomes globalmente únicos
var suffix = uniqueString(resourceGroup().id)
var baseClean = toLower(replace(baseName, '-', ''))

var tags = {
  Projeto: 'ChatTCU'
  Ambiente: 'infra-enxuta'
}

// ---------------------------------------------------------------------------
// 1) Log Analytics + Application Insights (telemetria)
// ---------------------------------------------------------------------------
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${baseName}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${baseName}'
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
  }
}

// ---------------------------------------------------------------------------
// 2) Azure OpenAI (LLM + embeddings)
// ---------------------------------------------------------------------------
resource openAi 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: '${baseName}-openai-${suffix}'
  location: location
  tags: tags
  kind: 'OpenAI'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    customSubDomainName: '${baseName}-openai-${suffix}'
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

@batchSize(1) // implantações de OpenAI precisam ser sequenciais
resource openAiDeploys 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = [
  for d in openAiDeployments: {
    parent: openAi
    name: d.name
    sku: {
      name: d.skuName
      capacity: d.capacity
    }
    properties: {
      model: {
        format: 'OpenAI'
        name: d.modelName
        version: d.modelVersion
      }
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
  }
]

// ---------------------------------------------------------------------------
// 3) Azure AI Search (índice / RAG) - populado depois pela "carga"
// ---------------------------------------------------------------------------
resource search 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: 'srch-${baseClean}-${suffix}'
  location: location
  tags: tags
  sku: { name: 'standard' }
  properties: {
    replicaCount: 1
    partitionCount: 1
    semanticSearch: 'standard'
    publicNetworkAccess: 'enabled'
    authOptions: {
      aadOrApiKey: { aadAuthFailureMode: 'http403' }
    }
    disableLocalAuth: false
  }
}

// ---------------------------------------------------------------------------
// 4) Cosmos DB (API MongoDB) - histórico de conversas e config de agentes
// ---------------------------------------------------------------------------
resource cosmos 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: 'cosmos-${baseClean}-${suffix}'
  location: location
  tags: tags
  kind: 'MongoDB'
  identity: { type: 'SystemAssigned' }
  properties: {
    databaseAccountOfferType: 'Standard'
    apiProperties: { serverVersion: '4.2' }
    capabilities: [ { name: 'EnableMongo' } ]
    minimalTlsVersion: 'Tls12'
    publicNetworkAccess: 'Enabled'
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
  }
}

// ---------------------------------------------------------------------------
// 5) Storage Account + container de blobs (documentos)
// ---------------------------------------------------------------------------
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'st${baseClean}${take(suffix, 8)}'
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    accessTier: 'Hot'
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      bypass: 'AzureServices'
      defaultAction: 'Allow'
    }
  }

  resource blob 'blobServices' = {
    name: 'default'
    resource container 'containers' = {
      name: 'documentos'
      properties: { publicAccess: 'None' }
    }
  }
}

// ---------------------------------------------------------------------------
// 6) Redis (cache / mensageria / auth)
// ---------------------------------------------------------------------------
resource redis 'Microsoft.Cache/redis@2024-03-01' = {
  name: 'redis-${baseClean}-${suffix}'
  location: location
  tags: tags
  properties: {
    enableNonSslPort: false
    minimumTlsVersion: '1.2'
    sku: {
      name: 'Basic'
      family: 'C'
      capacity: 0
    }
  }
}

// ---------------------------------------------------------------------------
// 7) Key Vault (cofre) + segredos que o backend lê via DefaultAzureCredential
// ---------------------------------------------------------------------------
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-${baseClean}-${take(suffix, 6)}'
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    publicNetworkAccess: 'Enabled'
  }
}

// String de conexão do Cosmos (formato MongoDB) montada a partir da chave primária
var cosmosConnStr = 'mongodb://${cosmos.name}:${cosmos.listKeys().primaryMasterKey}@${cosmos.name}.mongo.cosmos.azure.com:10255/?ssl=true&replicaSet=globaldb&retrywrites=false&maxIdleTimeMS=120000&appName=@${cosmos.name}@'
var searchUrl = 'https://${search.name}.search.windows.net'

// Segredos gravados no Key Vault com os nomes IDÊNTICOS aos que o backend lê.
// Declarados individualmente porque o Bicep não permite `for` sobre valores de
// runtime como listKeys()/listAdminKeys().
resource secStgName 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-BLOB-STG-NAME'
  properties: { value: storage.name }
}
resource secStgKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-BLOB-STG-KEY'
  properties: { value: storage.listKeys().keys[0].value }
}
resource secAppi 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'APPLICATIONINSIGHTS-CONNECTION-STRING'
  properties: { value: appInsights.properties.ConnectionString }
}
resource secSearchDocsName 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-DOCS-NAME'
  properties: { value: search.name }
}
resource secSearchDocsUrl 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-DOCS-URL'
  properties: { value: searchUrl }
}
resource secSearchDocsKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-DOCS-KEY'
  properties: { value: search.listAdminKeys().primaryKey }
}
resource secSearchSisName 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-SISTEMAS-NAME'
  properties: { value: search.name }
}
resource secSearchSisUrl 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-SISTEMAS-URL'
  properties: { value: searchUrl }
}
resource secSearchSisKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-SEARCH-SISTEMAS-KEY'
  properties: { value: search.listAdminKeys().primaryKey }
}
resource secCosmos 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-COSMOS-CONNECT-STR'
  properties: { value: cosmosConnStr }
}
// Sem APIM: apontamos o backend direto para o Azure OpenAI.
resource secApimBase 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'APIM-OPENAI-API-BASE'
  properties: { value: openAi.properties.endpoint }
}
resource secApimKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'APIM-OPENAI-API-KEY'
  properties: { value: openAi.listKeys().key1 }
}
resource secOpenAiEndpoint 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-OPENAI-POC-EASTUS2-ENDPOINT'
  properties: { value: openAi.properties.endpoint }
}
resource secOpenAiKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AZURE-OPENAI-POC-EASTUS2-API-KEY'
  properties: { value: openAi.listKeys().key1 }
}

// Concede "Key Vault Secrets User" ao principal que roda o backend (se informado)
var kvSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6' // Key Vault Secrets User
resource kvRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(backendPrincipalId)) {
  name: guid(keyVault.id, backendPrincipalId, kvSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', kvSecretsUserRoleId)
    principalId: backendPrincipalId
  }
}

// ---------------------------------------------------------------------------
// Saídas úteis para preencher o .env do backend
// ---------------------------------------------------------------------------
output AZURE_KEYVAULT_URL string = keyVault.properties.vaultUri
output AZURE_OPENAI_ENDPOINT string = openAi.properties.endpoint
output AZURE_SEARCH_DOCS_URL string = 'https://${search.name}.search.windows.net'
output COSMOS_ACCOUNT_NAME string = cosmos.name
output STORAGE_ACCOUNT_NAME string = storage.name
output REDIS_HOST string = '${redis.name}.redis.cache.windows.net'
output APP_INSIGHTS_CONNECTION string = appInsights.properties.ConnectionString
