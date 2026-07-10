using 'service-bus.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
param location = 'eastus'
param baseName = 'chattcu-dev'
var lock = 'NotSpecified'
param keyVaultName = 'kv-chattcu-dev'
param apimServiceName = 'apim-tcu-ai-dev'
param logWorskpaceName = '${abbrs.operationalInsightsWorkspaces}${baseName}'
param applicationInsightsName = '${abbrs.insightsComponents}${baseName}'
param vnetInfo = {
  name: 'vnet-IA-dese-eastus-001'
  rg: 'rg-IA-dese-vnet-eastus'
  defaultSubnet: {
    name: '${abbrs.networkVirtualNetworksSubnets}${baseName}'
    addressPrefix: '172.24.84.0/27'
    caeAddressPrefix: '172.24.84.64/26'
    caeRouteTableId: 'rt-default-apim-tcu-ai-integration-dev'
  }
}
param acrInfo = {
  name: '${abbrs.containerRegistryRegistries}chattcudev'
  location: location
  lock: lock
  networkRuleAction: 'Deny'
}
param containerAppsEnvInfo = {
  name: '${abbrs.appManagedEnvironments}${baseName}'
  location: location
  lock: lock
  mtls: false
  workloadProfiles: [
    {
      name: 'Consumption'
      workloadProfileType: 'Consumption'
    }
  ]
}


param serviceBusNamespaceInfo = {
  name: 'svcbus-${baseName}'
  skuName: 'Basic'
}

param serviceBusQueuesList = [
{
  name: 'dev-queue'
  properties: {
    lockDuration: 'PT5M'
    maxSizeInMegabytes: 1024
    requiresDuplicateDetection: false
    requiresSession: false
    defaultMessageTimeToLive: 'P14D'
    deadLetteringOnMessageExpiration: false
    duplicateDetectionHistoryTimeWindow: 'PT10M'
    maxDeliveryCount: 2
    autoDeleteOnIdle: 'P10675199DT2H48M5.4775807S'
    enablePartitioning: false
    enableExpress: false
    maxMessageSizeInKilobytes: 256
  }
}
{
  name: 'dev-queue-trechos'
  properties: {
    lockDuration: 'PT5M'
    maxSizeInMegabytes: 1024
    requiresDuplicateDetection: false
    requiresSession: false
    defaultMessageTimeToLive: 'P14D'
    deadLetteringOnMessageExpiration: false
    duplicateDetectionHistoryTimeWindow: 'PT10M'
    maxDeliveryCount: 5
    autoDeleteOnIdle: 'P10675199DT2H48M5.4775807S'
    enablePartitioning: false
    enableExpress: false
    maxMessageSizeInKilobytes: 256
  }
}
]


param ResumosContainerInfo = {
  name: 'indexar-resumos-container'
  properties: {
    configuration: {
      activeRevisionsMode: 'Single'
      identitySettings: []
      maxInactiveRevisions: 100
      secrets: [
        {
          name: 'reg-pswd-d0cdad6f-8eb7'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/CRCHATTCUDEV-KEY'
          identity: 'system'
        }
        {
          name: 'openai-embedding-api-version'
          value: '2023-05-15'
        }
        {
          name: 'account-conn-str'
          KeyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/ACCOUNT-CONN-STR'
          identity: 'system'
        }
        {
          name: 'applicationinsights-connection-string'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APPLICATIONINSIGHTS-CONNECTION-STRING'
          identity: 'system'
        }
        {
          name: 'queue-name'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/QUEUE-NAME'
          identity: 'system'
        }
        {
          name: 'account-url'
          value: 'https://stchattcudev.blob.core.windows.net/'
        }
        {
          name: 'apim-openai-endpoint'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APIM-OPENAI-ENDPOINT'
          identity: 'system'
        }
        {
          name: 'apim-openai-api-key'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APIM-OPENAI-API-KEY'
          identity: 'system'
        }
        {
          name: 'aisearch-key'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/AZURE-SEARCH-KEY'
          identity: 'system'
        }
        {
          name: 'namespace-connection-str'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/NAMESPACE-CONNECTION-STR'
          identity: 'system'
        }
        {
          name: 'aisearch-index'
          value: 'docs-functionapp-dev'
        }
        {
          name: 'openai-embedding-deployment-name'
          value: 'text-embedding-3-small'
        }
        {
          name: 'aisearch-endpoint'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/AZURE-SEARCH-URL'
          identity: 'system'
        }
        {
          name: 'crchattcudevazurecrio-crchattcudev'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/CRCHATTCUDEV-KEY'
          identity: 'system'
        }
      ]
      registries: [
        {
          identity: 'system'
          passwordSecretRef: 'crchattcudevazurecrio-crchattcudev'
          server: '${acrInfo.name}.azurecr.io'
          username: acrInfo.name
        }
      ]
    }
    template: {
      containers: [
        {
          image: '${acrInfo.name}.azurecr.io/resumos:829548f'
          imageType: 'ContainerImage'
          name: 'indexar-resumos-container'
          env: [
            {
              name: 'ACCOUNT_URL'
              secretRef: 'account-url'
            }
            {
              name: 'AISEARCH_ENDPOINT'
              secretRef: 'aisearch-endpoint'
            }
            {
              name: 'AISEARCH_INDEX'
              secretRef: 'aisearch-index'
            }
            {
              name: 'NAMESPACE_CONNECTION_STR'
              secretRef: 'namespace-connection-str'
            }
            {
              name: 'QUEUE_NAME'
              secretRef: 'queue-name'
            }
            {
              name: 'APIM_OPENAI_ENDPOINT'
              secretRef: 'apim-openai-endpoint'
            }
            {
              name: 'APIM_OPENAI_API_KEY'
              secretRef: 'apim-openai-api-key'
            }
            {
              name: 'OPENAI_EMBEDDING_DEPLOYMENT_NAME'
              secretRef: 'openai-embedding-deployment-name'
            }
            {
              name: 'OPENAI_EMBEDDING_API_VERSION'
              secretRef: 'openai-embedding-api-version'
            }
            {
              name: 'ACCOUNT_CONN_STR'
              secretRef: 'account-conn-str'
            }
            {
              name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
              secretRef: 'applicationinsights-connection-string'
            }
            {
              name: 'AISEARCH_KEY'
              secretRef: 'aisearch-key'
            }
          ]
          resources: {
            cpu: 2
            memory: '4Gi'
          }
        }
      ]
      scale: {
        maxReplicas: 10
        minReplicas: 1
        rules: [
          {
            custom: {
              identity: 'system'
              metadata: {
                messageCount: '2'
                namespace: serviceBusNamespaceInfo.name
                queueName: serviceBusQueuesList[0].name
              }
              type: 'azure-servicebus'
            }
            name: 'servicebus-queue-scale'
          }
        ]
      }
    }
  }   
}
param TrechosContainerInfo = {
  name: 'indexar-trechos-container'
  properties: {
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      maxInactiveRevisions: 100
      secrets: [
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APPLICATIONINSIGHTS-CONNECTION-STRING'
          name:        'applicationinsights-connection-string'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/AZURE-SEARCH-KEY'
          name:        'aisearch-key'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APIM-OPENAI-API-KEY'
          name: 'apim-openai-api-key'}
          {
          name: 'account-conn-str'
          KeyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/ACCOUNT-CONN-STR'
          identity: 'system'
          }
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/QUEUE-NAME-TRECHOS'
          name: 'queue-name'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/NAMESPACE-CONNECTION-STR-TRECHOS'
          name: 'namespace-connection-str'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/APIM-OPENAI-ENDPOINT'
          name: 'apim-openai-endpoint'}
          {value: 'docs-functionapp-dev'
          name: 'aisearch-index'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/NAMESPACE-CONNECTION-STR-TRECHOS'
          name: 'connection-string-secret'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/AZURE-SEARCH-URL'
          name: 'aisearch-endpoint'}
          {identity:    'system'
          keyVaultUrl: 'https://${keyVaultName}.vault.azure.net/secrets/CRCHATTCUDEV-KEY'
          name: 'crchattcudevazurecrio-crchattcudev'}
          {value: '2023-05-15'
          name: 'openai-embedding-api-version'}
          {value: 'text-embedding-3-small'
          name: 'openai-embedding-deployment-name'}
      ]
      registries: [
        {
          identity: 'system'
          passwordSecretRef: 'crchattcudevazurecrio-crchattcudev'
          server: '${acrInfo.name}.azurecr.io'
          username: acrInfo.name
        }
      ]
    }
    template: {
      containers: [
        {
          env: [
              {name:      'AISEARCH_ENDPOINT'
              secretRef: 'aisearch-endpoint'}     
              {name:      'AISEARCH_INDEX'
              secretRef: 'aisearch-index'}
              {
              name: 'ACCOUNT_CONN_STR'
              secretRef: 'account-conn-str'
              }             
              {name:      'NAMESPACE_CONNECTION_STR'
              secretRef: 'namespace-connection-str'}           
              {name:      'QUEUE_NAME'
              secretRef: 'queue-name'}           
              {name:      'APIM_OPENAI_ENDPOINT'
              secretRef: 'apim-openai-endpoint'}           
              {name:      'APIM_OPENAI_API_KEY'
              secretRef: 'apim-openai-api-key'}   
              {name:      'OPENAI_EMBEDDING_DEPLOYMENT_NAME'
              secretRef: 'openai-embedding-deployment-name'}
              {name:      'OPENAI_EMBEDDING_API_VERSION'
              secretRef: 'openai-embedding-api-version'}
              {name:      'APPLICATIONINSIGHTS_CONNECTION_STRING'
              secretRef: 'applicationinsights-connection-string'}
              {name:      'AISEARCH_KEY'
              secretRef: 'aisearch-key'}
          ]
          image: '${acrInfo.name}.azurecr.io/trechos:5ccc42d'
          imageType: 'ContainerImage'
          name: 'indexar-trechos-container'
          resources: {
            cpu: 2
            memory: '4Gi'
          }
          volumeMounts: []
        }
      ]
      scale: {
        maxReplicas: 10
        minReplicas: 1
        rules: [
          {
            custom: {
              auth: [
                {
                  secretRef: 'connection-string-secret'
                  triggerParameter: 'connection'
                }
              ]
              identity: 'system'
              metadata: {
                messageCount: '2'
                namespace: serviceBusNamespaceInfo.name
                queueName: serviceBusQueuesList[1].name
              }
              type: 'azure-servicebus'
            }
            name: 'servicebus-queue-scale'
          }
        ]
      }
    }
  }   
}
