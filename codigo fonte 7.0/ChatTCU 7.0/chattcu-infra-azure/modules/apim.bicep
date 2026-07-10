import { ApimInfoType } from 'types.bicep'
param apimInfo ApimInfoType
param location string = apimInfo.location
param apimName string = apimInfo.name
param tags object
param properties object = apimInfo.properties
param openAIServiceName string = apimInfo.openAIServiceName
param openAPIDefinition string = apimInfo.openAPIDefinition
param Backends array = apimInfo.Backends

resource apim 'Microsoft.ApiManagement/service@2024-06-01-preview' = {
  location: location
  name: apimName
  identity: {
    type: 'SystemAssigned'
  }
  properties: properties
  sku: {
    capacity: apimInfo.capacity
    name: apimInfo.sku
  }
  tags: tags
}

output apimPrincipalId string = apim.identity.principalId

resource OpenAIAPI 'Microsoft.ApiManagement/service/apis@2024-06-01-preview' = {
  parent: apim
  name: 'openai-tcu'
  properties: {
    apiType: 'http'
    contact: {
      email: 'selmison.miranda@tcu.gov.br'
      name: 'Selmison'
    }
    description: 'Azure OpenAI APIs for completions and search'
    displayName: 'Azure OpenAI Service API'
    format: 'openapi+json-link'
    isCurrent: true
    path: 'openai'
    protocols: [
      'https'
    ]
    sourceApiId: openAIServiceName
    subscriptionRequired: true
    type: 'http'
    value: openAPIDefinition
  }
}

resource policyFragments 'Microsoft.ApiManagement/service/policyFragments@2024-06-01-preview' = [for Index in apimInfo.policyFragments:{
  parent: apim
  name: Index.name
  properties: {
    description: Index.name
    format: 'xml'
    value: Index.content
  }
}]

param BackendDefaultProperties object = {
  protocol: 'http'
  type: 'Single'
}

param BackendCustomProperties object ? 
resource Backend 'Microsoft.ApiManagement/service/backends@2024-06-01-preview' = [for BackendIndex in Backends:{
  parent: apim
  name: BackendIndex
  properties: shallowMerge([{url: 'https://${BackendIndex}.openai.azure.com/openai' }, ((!empty(BackendCustomProperties))) ? shallowMerge([BackendDefaultProperties, BackendCustomProperties]) : BackendDefaultProperties])
}]

output Name string = apim.name
