import { FunctionAppInfoType } from 'types.bicep'
@description('Function App Info')
param functionAppInfo FunctionAppInfoType

@description('APIM OpenAI Subscription reference - "/apis", "apis/{apiId}", "/products/{productId}"')
param apimOpenAISubsID string

@description('Resource ID of Container Apps Environment')
param containerAppsEnvId string

param logAnalyticsWorkspaceName string
param applicationInsightsName string

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
}

resource applicationInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: applicationInsightsName
}

var roleDefinitionIds = [
  '3913510d-42f4-4e42-8a64-420c390055eb' // Monitoring Metrics Publisher
  '7f951dda-4ed3-4680-a7ca-43fe172d538d' // AcrPull
  '8ebe5a00-799e-43f5-93ac-243d3dce84a7' // Search Index Data Contributor
  '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1' // Storage Blob Data Reader
]
// https://learn.microsoft.com/en-us/azure/azure-monitor/app/azure-ad-authentication?tabs=python#configure-and-enable-microsoft-entra-id-based-authentication
@batchSize(1)
module resourceGroupRoleAssignment 'rgRoleAssignment.bicep' = [
  for (roleDefinitionId, i) in (roleDefinitionIds): {
    name: 'rgRoleAssignment-${functionAppInfo.name}-${i}'
    scope: resourceGroup()
    params: {
      principalId: funcApp.identity.principalId
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    }
  }
]

// https://learn.microsoft.com/en-us/azure/azure-monitor/data-sources#azure-resources
resource funcDiagSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: funcApp
  name: logAnalyticsWorkspaceName
  properties: {
    workspaceId: logAnalyticsWorkspace.id
    logs: [
      {
        categoryGroup: 'AllLogs'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
      {
        categoryGroup: 'audit'
        enabled: false
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
  }
}

resource acrService 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' existing = {
  name: functionAppInfo.acrName
}

resource funcStgAccount 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  // scope: resourceGroup('c43a1fd1-4604-4581-933f-750188c2632b', 'rg-chattcu-dev')
  name: functionAppInfo.funcStorageAccountName
}
var funcStgAccountConnStr = 'DefaultEndpointsProtocol=https;AccountName=${funcStgAccount.name};EndpointSuffix=${environment().suffixes.storage};AccountKey=${funcStgAccount.listKeys().keys[0].value}'

resource appStgAccount 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  // scope: resourceGroup('c43a1fd1-4604-4581-933f-750188c2632b', 'rg-chattcu-dev')
  name: functionAppInfo.appStorageAccountName
}
var appStgAccountConnStr = 'DefaultEndpointsProtocol=https;AccountName=${appStgAccount.name};EndpointSuffix=${environment().suffixes.storage};AccountKey=${appStgAccount.listKeys().keys[0].value}'

resource funcApp 'Microsoft.Web/sites@2023-12-01' = {
  name: functionAppInfo.name
  location: functionAppInfo.location
  // https://github.com/Azure/app-service-linux-docs/blob/master/Things_You_Should_Know/kind_property.md
  // https://learn.microsoft.com/en-us/azure/azure-functions/functions-infrastructure-as-code?pivots=premium-plan&tabs=bicep%2Clinux%2Cdevops#create-the-function-app
  kind: 'functionapp,linux,container,azurecontainerapps'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerAppsEnvId
    workloadProfileName: functionAppInfo.workloadProfileName
    resourceConfig: {
      cpu: 2
      memory: functionAppInfo.memory
    }
    enabled: true
    hostNamesDisabled: false
    scmSiteAlsoStopped: false
    siteConfig: {
      http20Enabled: true
      localMySqlEnabled: false
      netFrameworkVersion: 'v4.6'
      // https://learn.microsoft.com/en-us/azure/azure-functions/functions-app-settings#linuxfxversion
      // https://learn.microsoft.com/en-us/azure/azure-functions/functions-app-settings#custom-images
      linuxFxVersion: functionAppInfo.linuxFxVersion
      functionAppScaleLimit: functionAppInfo.functionAppScaleLimit
      minimumElasticInstanceCount: functionAppInfo.minimumElasticInstanceCount
      appSettings: [
        // https://learn.microsoft.com/en-us/azure/azure-functions/functions-app-settings
        {
          // https://learn.microsoft.com/en-us/azure/azure-functions/durable/quickstart-python-vscode?tabs=linux%2Cazure-cli-set-indexing-flag&pivots=python-mode-decorators#enable-v2-programming-model
          name: 'AzureWebJobsFeatureFlags'
          value: 'EnableWorkerIndexing'
        }
        {
          name: 'DOCKER_REGISTRY_SERVER_URL'
          value: '${acrService.name}.azurecr.io'
        }
        {
          name: 'DOCKER_REGISTRY_SERVER_USERNAME'
          value: acrService.listCredentials().username
        }
        {
          name: 'DOCKER_REGISTRY_SERVER_PASSWORD'
          value: acrService.listCredentials().passwords[0].value
        }
        {
          name: 'AISEARCH_ENDPOINT'
          value: 'https://srch-chattcu-dev.search.windows.net'
        }
        {
          name: 'AISEARCH_INDEX'
          value: 'docs-functionapp-dev'
        }
        {
          name: 'OPENAI_EMBEDDING_DEPLOYMENT_NAME'
          value: 'Text-Embedding-Ada-002'
        }
        {
          name: 'OPENAI_EMBEDDING_API_VERSION'
          value: '2024-04-01-preview'
        }
        {
          name: 'APIM_OPENAI_ENDPOINT'
          value: 'https://apim-tcu-ai.azure-api.net'
        }
        {
          name: 'APIM_OPENAI_API_KEY'
          value: listSecrets(apimOpenAISubsID, '2023-05-01-preview').primaryKey
        }
        {
          name: 'OPENAI_GPT_DEPLOYMENT_NAME'
          value: 'GPT-4-Turbo'
        }
        {
          name: 'OPENAI_GPT_API_VERSION'
          value: '2024-02-15-preview'
        }
        {
          name: 'OPENAI_GPT_DEPLOYMENT_NAME'
          value: 'GPT-4-Turbo'
        }
        {
          name: 'OPENAI_GPT_API_VERSION'
          value: '2024-02-15-preview'
        }
        {
          name: 'BLOB_DOCS_URL'
          value: 'https://${appStgAccount.name}.blob.${environment().suffixes.storage}'
        }
        {
          name: 'BLOB_DOCS_CONN_STR'
          value: appStgAccountConnStr
        }
        {
          name: 'FUNCTIONS_EXTENSION_VERSION'
          value: '~4'
        }
        {
          name: 'FUNCTIONS_WORKER_RUNTIME'
          value: 'python'
        }
        {
          name: 'AzureWebJobsStorage'
          value: funcStgAccountConnStr
        }
        {
          name: 'WEBSITE_CONTENTAZUREFILECONNECTIONSTRING'
          value: funcStgAccountConnStr
        }
        {
          name: 'WEBSITE_CONTENTSHARE'
          value: toLower(functionAppInfo.name)
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: applicationInsights.properties.ConnectionString
        }
      ]
    }
  }
}

resource funcLock 'Microsoft.Authorization/locks@2020-05-01' = if (functionAppInfo.lock != 'NotSpecified') {
  name: '${functionAppInfo.name}-lock'
  scope: funcApp
  properties: {
    level: functionAppInfo.lock
    notes: functionAppInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

output id string = funcApp.id
output principalId string = funcApp.identity.principalId
