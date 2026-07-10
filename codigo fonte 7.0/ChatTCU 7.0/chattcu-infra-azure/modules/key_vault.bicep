import { KeyVaultInfoType } from 'types.bicep'
@description('Key Vault Info')
param keyVaultInfo KeyVaultInfoType

@description('VNet Resource Group Name')
param vnetRGName string

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('Private endpoint')
param peGroupId string

import { AISearchInfoType } from 'types.bicep'
@description('AI Search List')
param aiSearchInfoList AISearchInfoType[]

@description('Cosmos MongoDB Name')
param cosmosMongoDBName string

@description('Storage Account Name')
param stgAccountName string

@description('Application Insights Name')
param appiName string

@description('APIM OpenAI Subscription reference - "/apis", "apis/{apiId}", "/products/{productId}"')
param apimOpenAISubsID string

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultInfo.name
  location: keyVaultInfo.location
  properties: {
    enableSoftDelete: keyVaultInfo.enableSoftDelete
    softDeleteRetentionInDays: keyVaultInfo.softDeleteRetentionInDays
    sku: {
      family: keyVaultInfo.skuFamily
      name: keyVaultInfo.skuName
    }
    enableRbacAuthorization: keyVaultInfo.enableRbacAuthorization
    tenantId: subscription().tenantId
    publicNetworkAccess: keyVaultInfo.enablePublicNetworkAccess ? 'Enabled' : 'Disabled'
  }
}

resource stg 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: stgAccountName
}

resource stgName 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'AZURE-BLOB-STG-NAME'
  parent: keyVault
  properties: {
    value: stg.name
  }
}

resource stgKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'AZURE-BLOB-STG-KEY'
  parent: keyVault
  properties: {
    value: stg.listKeys().keys[0].value
  }
}

resource appi 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appiName
}

resource appiConnStr 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'APPLICATIONINSIGHTS-CONNECTION-STRING'
  parent: keyVault
  properties: {
    value: appi.properties.ConnectionString
  }
}
resource aiSearch 'Microsoft.Search/searchServices@2023-11-01' existing = [
  for aiSearchInfo in (aiSearchInfoList ?? []): {
    name: aiSearchInfo.name
  }
]

resource srcUrl 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = [
  for aiSearchInfo in (aiSearchInfoList ?? []): {
    name: 'AZURE-SEARCH-${toUpper(aiSearchInfo.type)}-URL'
    parent: keyVault
    properties: {
      value: 'https://${aiSearchInfo.name}.search.windows.net'
    }
  }
]

resource srcName 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = [
  for aiSearchInfo in (aiSearchInfoList ?? []): {
    name: 'AZURE-SEARCH-${toUpper(aiSearchInfo.type)}-NAME'
    parent: keyVault
    properties: {
      value: aiSearchInfo.name
    }
  }
]

resource srcKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = [
  for (aiSearchInfo, i) in (aiSearchInfoList ?? []): {
    name: 'AZURE-SEARCH-${toUpper(aiSearchInfo.type)}-KEY'
    parent: keyVault
    properties: {
      value: aiSearch[i].listAdminKeys().primaryKey
    }
  }
]

resource cosmosDB 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' existing = {
  name: cosmosMongoDBName
}

var cosmosConnectStr = 'mongodb://${cosmosDB.name}:${cosmosDB.listKeys().primaryMasterKey}@${cosmosDB.name}.mongo.cosmos.azure.com:10255/?ssl=true&replicaSet=globaldb&retrywrites=false&maxIdleTimeMS=120000&appName=@${cosmosDB.name}@'
resource cosmosKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'AZURE-COSMOS-CONNECT-STR'
  parent: keyVault
  properties: {
    value: cosmosConnectStr
  }
}

resource apimOpenAIKey 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  name: 'APIM-OPENAI-API-KEY'
  parent: keyVault
  properties: {
    value: listSecrets(apimOpenAISubsID, '2023-05-01-preview').primaryKey
  }
}

module prvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: 'pe-${keyVaultInfo.name}'
  params: {
    location: keyVaultInfo.location
    name: 'pe-${keyVaultInfo.name}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: keyVault.id
  }
}

var roleAssignments = keyVaultInfo.roleAssignments
@batchSize(1)
module resourceGroupRoleAssignment 'rgRoleAssignment.bicep' = [
  for (roleAssignment, index) in (roleAssignments ?? []): {
    name: 'rgRoleAssignment-${keyVaultInfo.name}-${index}'
    scope: resourceGroup()
    params: {
      principalId: roleAssignment.principalId
      // principalType: roleAssignment.?principalType
      roleDefinitionId: subscriptionResourceId(
        'Microsoft.Authorization/roleDefinitions',
        roleAssignment.roleDefinitionIdOrName
      )
    }
  }
]

resource keyVaultLock 'Microsoft.Authorization/locks@2020-05-01' = if (keyVaultInfo.lock != 'NotSpecified') {
  name: '${keyVaultInfo.name}-lock'
  scope: keyVault
  properties: {
    level: keyVaultInfo.lock
    notes: keyVaultInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

@description('Key Vault Id')
output id string = keyVault.id

