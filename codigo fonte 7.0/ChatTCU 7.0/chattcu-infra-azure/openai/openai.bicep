param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param location string
param contactemail string
targetScope = 'subscription'
import { azureOpenAIInfotype } from '../modules/types.bicep'
param azureOpenAIInfo azureOpenAIInfotype
param azureOpenAIInfo2 azureOpenAIInfotype ?
param vnetInfo object
var vnetRGName = vnetInfo.rg
param subnetRef2 string
param dev bool

module rgAzureOpenAI '../modules/rg-azure-open-ai.bicep' = [for Index in azureOpenAIInfo.name: {
  name: Index.name
  scope: subscription(Index.subscriptionId)
  params: {
    location: location
    azureOpenAIInfo: azureOpenAIInfo
    tags: tags
    Index: Index
    rgName: dev ? 'rg-chattcu-dev' : 'rg-${Index.name}'
    subnetRef: Index.subnetRef
    vnetRGName: vnetRGName
  }
}]

module rgAzureOpenAI2 '../modules/rg-azure-open-ai.bicep' = [for Index in azureOpenAIInfo2.name: {
  name: Index.name
  scope: subscription(Index.subscriptionId)
  params: {
    location: 'eastus2'
    azureOpenAIInfo: azureOpenAIInfo2
    tags: tags
    Index: Index
    rgName: Index.rg
    subnetRef: Index.subnetRef
    vnetRGName: vnetRGName
  }
}]

module ApimRoleassignments '../modules/apim-role-assignment.bicep' = [for Index in azureOpenAIInfo.name: {
  name: 'RoleAssignment${Index.name}'
  params: {
    ApimName: dev ? 'apim-tcu-ai-dev' : 'apim-tcu-ai'
    OpenAIName: Index.name
    apimSubscriptionID: subscription().id
    openAiSubscriptionID: Index.subscriptionId
    dev: dev
  }
}]
