param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param contactemail string
param baseName string
var abbrs = loadJsonContent('../abbreviations.json')
targetScope = 'subscription'
param apimServiceName string
param vnetInfo object
param logWorskpaceName string
param applicationInsightsName string
var vnetRGName = vnetInfo.rg
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'
param keyVaultInfo object
import { CosmosMongoDBInfoType } from '../modules/types.bicep'
@description('Comos MongoDB Info')
param cosmosMongoDBInfo CosmosMongoDBInfoType
import { AISearchInfoType } from '../modules/types.bicep'
@description('AI Search Info List')
param aiSearchInfoList AISearchInfoType[]
import { StorageAccountInfoType } from '../modules/types.bicep'
@description('Storage Account Info')
param stgAccountInfo StorageAccountInfoType
import { ApimOpenAISubsInfoType } from '../modules/types.bicep'
@description('Apim OpenAI Subscriptions Info')
param apimOpenAISubsInfo ApimOpenAISubsInfoType
var peGroupIds = {
  acr: 'registry'
  aiSearch: 'searchService'
  cognitiveServices: 'account'
  cosmosMongoDB: 'MongoDB'
  keyVault: 'vault'
  stgAccount: 'blob'
}
resource rg 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: '${abbrs.resourcesResourceGroups}${baseName}'
}

resource rgApim 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: apimOpenAISubsInfo.rgName
}

module apimOpenAISubs '../modules/apim_subs.bicep' = {
  scope: rgApim
  name: 'apimOpenAISubs'
  params: {
    apimOpenAISubsInfo: apimOpenAISubsInfo
  }
}
module keyVault '../modules/key_vault.bicep' = {
  scope: rg
  name: 'keyVault'
  params: {
    keyVaultInfo: keyVaultInfo
    cosmosMongoDBName: cosmosMongoDBInfo.name
    aiSearchInfoList: aiSearchInfoList
    stgAccountName: stgAccountInfo.name
    appiName: applicationInsightsName
    apimOpenAISubsID: apimOpenAISubs.outputs.id
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.keyVault
  }
}
