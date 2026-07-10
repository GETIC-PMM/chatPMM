param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param location string
param contactemail string
targetScope = 'subscription'
import { ApimInfoType, azureOpenAIInfotype } from '../modules/types.bicep'
param apimInfo ApimInfoType
param apimRGName string
param dev bool
param azureOpenAIName string
resource rg 'microsoft.resources/resourcegroups@2024-07-01' = {
  name: apimRGName
  location: location
  tags: tags
}
resource rgAzureOpenAIdev 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: 'rg-${azureOpenAIName}'
}
resource azureOpenAIdev 'Microsoft.CognitiveServices/accounts@2023-05-01' existing = {
  name: azureOpenAIName
  scope: rgAzureOpenAIdev
}

var BackendCustomPropertiesdev = {
  credentials: {
    authorization: {
      parameter: 'api-key'
      scheme: azureOpenAIdev.listKeys().key[0].value
    }
  }
}

module apim '../modules/apim.bicep' = {
  name: apimInfo.name
  scope: rg
  params: {
    apimInfo: apimInfo
    tags: tags
    BackendCustomProperties: dev ? BackendCustomPropertiesdev : {}
  }
}
