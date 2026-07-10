import { FuncStorageAccountInfoType } from 'types.bicep'
@description('Storage Account Info')
param funcStgAccountInfo FuncStorageAccountInfoType

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('VNet Resource Group Name')
param vnetRGName string

resource funcStgAccount 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: funcStgAccountInfo.name
  location: funcStgAccountInfo.location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    publicNetworkAccess: 'Disabled'
    supportsHttpsTrafficOnly: true
    defaultToOAuthAuthentication: true
  }
}

resource funcFileService 'Microsoft.Storage/storageAccounts/fileServices@2023-05-01' = {
  parent: funcStgAccount
  name: 'default'
  properties: {
    shareDeleteRetentionPolicy: {
      days: 14
      enabled: true
    }
  }
}

resource file 'Microsoft.Storage/storageAccounts/fileServices/shares@2023-05-01' = [
  for funcAppName in funcStgAccountInfo.funcAppNames: {
    parent: funcFileService
    name: toLower(funcAppName)
    properties: {
      accessTier: 'TransactionOptimized'
      shareQuota: 102400
    }
  }
]

resource funcStgAccountLock 'Microsoft.Authorization/locks@2020-05-01' = if (funcStgAccountInfo.lock != 'NotSpecified') {
  name: '${funcStgAccountInfo.name}-lock'
  scope: funcStgAccount
  properties: {
    level: funcStgAccountInfo.lock
    notes: funcStgAccountInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

// https://learn.microsoft.com/en-us/azure/azure-functions/configure-networking-how-to?tabs=templates#2-create-a-secured-storage-account
// https://learn.microsoft.com/en-us/azure/azure-functions/storage-considerations?tabs=azure-cli#storage-account-requirements
module funcStgAccountPrvtEndpoint 'prvt-endpoints.bicep' = [
  for groupId in ['blob', 'file', 'queue', 'table']: {
    scope: resourceGroup(vnetRGName)
    name: 'pe-${funcStgAccountInfo.name}-${groupId}'
    params: {
      location: funcStgAccountInfo.location
      name: 'pe-${funcStgAccountInfo.name}-${groupId}'
      subnetRef: subnetRef
      // https://learn.microsoft.com/en-us/azure/storage/common/storage-private-endpoints#dns-changes-for-private-endpoints
      groupId: groupId
      privateLinkServiceId: funcStgAccount.id
    }
  }
]

output id string = funcStgAccount.id
