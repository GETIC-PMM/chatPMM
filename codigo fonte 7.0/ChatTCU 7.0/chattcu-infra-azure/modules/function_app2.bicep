param FunctionApp2Info object
param location string = FunctionApp2Info.location
param functionAppName string = FunctionApp2Info.functionAppName
param storageAccountName string = FunctionApp2Info.storageAccountName
param functionWorkerRuntime string = FunctionApp2Info.functionWorkerRuntime
param applicationInsights object
param hostingPlan object
param storageAccountKeys string
param tags object
param functionName string = FunctionApp2Info.functionName
param appSettingsCustom array ?
param appSettings array = [
        {
          name: 'AzureWebJobsStorage'
          value: 'DefaultEndpointsProtocol=https;AccountName=${storageAccountName};EndpointSuffix=${environment().suffixes.storage};AccountKey=${storageAccountKeys}'
        }
        {
          name: 'WEBSITE_CONTENTAZUREFILECONNECTIONSTRING'
          value: 'DefaultEndpointsProtocol=https;AccountName=${storageAccountName};EndpointSuffix=${environment().suffixes.storage};AccountKey=${storageAccountKeys}'
        }
        {
          name: 'WEBSITE_CONTENTSHARE'
          value: toLower(functionAppName)
        }
        {
          name: 'FUNCTIONS_EXTENSION_VERSION'
          value: '~4'
        }
        {
          name: 'WEBSITE_NODE_DEFAULT_VERSION'
          value: '~14'
        }
        {
          name: 'APPINSIGHTS_INSTRUMENTATIONKEY'
          value: applicationInsights.properties.InstrumentationKey
        }
        {
          name: 'FUNCTIONS_WORKER_RUNTIME'
          value: functionWorkerRuntime
        }
]
output appSettings array = ((!empty(appSettingsCustom))) ? concat(appSettings, appSettingsCustom) : appSettings
param connectionStringCustom array ?
param connectionString array = []
output connectionString array = ((!empty(connectionStringCustom))) ? concat(connectionString, connectionStringCustom) : connectionString


resource functionApp 'Microsoft.Web/sites@2021-03-01' = {
  name: functionAppName
  location: location
  kind: 'functionapp'
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: hostingPlan.id
    siteConfig: {
      appSettings: appSettings
      connectionStrings: connectionString
      ftpsState: 'FtpsOnly'
      minTlsVersion: '1.2'
    }
    httpsOnly: true
  }
}

resource functionsymbolicname 'Microsoft.Web/sites/functions@2024-04-01' = {
  parent: functionApp
  name: functionName
}

resource functionkey 'Microsoft.Web/sites/functions/keys@2024-04-01' = {
  parent: functionsymbolicname
  name: 'primary_key'
}
var hostKeys = listKeys(functionApp.id, '2021-03-01')
output FunctionPrimaryKey string = hostKeys.functionKeys.default
output FunctionDefaultHostname string = functionApp.properties.defaultHostName
