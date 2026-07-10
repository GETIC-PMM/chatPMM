param StorageAccountName string

resource storageAccount 'Microsoft.Storage/storageAccounts@2022-09-01' existing = {
  name: StorageAccountName
}

resource storageAccountTableServices 'Microsoft.Storage/storageAccounts/tableServices@2023-05-01' existing = {
  parent: storageAccount
  name: 'default'
}

resource stgAccountkvTable 'Microsoft.Storage/storageAccounts/tableServices/tables@2022-09-01' = {
  parent: storageAccountTableServices
  name: 'AIKeyValueStore'
  properties: {}
}

output name string = stgAccountkvTable.name
