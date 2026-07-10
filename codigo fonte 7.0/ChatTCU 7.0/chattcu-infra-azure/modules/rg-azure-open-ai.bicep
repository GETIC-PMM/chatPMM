param Index object
import {azureOpenAIInfotype} from 'types.bicep'
param azureOpenAIInfo azureOpenAIInfotype
param location string
param tags object
targetScope = 'subscription'
param rgName string
@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string
@description('VNet Resource Group Name')
param vnetRGName string
resource rg 'microsoft.resources/resourcegroups@2024-07-01' = {
  name: rgName
  location: location
  tags: tags
}

module azureOpenAI 'azure-openai.bicep' = {
  name: Index.name
  scope: rg
  params: {
    azureOpenAIInfo: azureOpenAIInfo
    Index: Index
    tags: tags
    peGroupId: 'account'
    subnetRef: subnetRef
    vnetRGName: vnetRGName
  }
}
