param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param contactemail string
import { AISearchInfoType } from '../modules/types.bicep'
@description('AI Search Info List')
param aiSearchInfoList AISearchInfoType[]
param baseName string
var abbrs = loadJsonContent('../abbreviations.json')
targetScope = 'subscription'
param rgLocation string = 'brazilsouth'
param vnetInfo object
var vnetRGName = vnetInfo.rg
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'
import { CosmosMongoDBInfoType } from '../modules/types.bicep'
@description('Comos MongoDB Info')
param cosmosMongoDBInfo CosmosMongoDBInfoType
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



module aiSearchService '../modules/ai_search.bicep' = [
  for aiSearchInfo in (aiSearchInfoList ?? []): {
    scope: rg
    name: aiSearchInfo.name
    params: {
      aiSearchInfo: aiSearchInfo
      vnetRGName: vnetRGName
      subnetRef: subnetRef
      peGroupId: peGroupIds.aiSearch
     }
  }
]

module cosmosMongoDB '../modules/cosmos_mongodb.bicep' = {
  scope: rg
  name: 'cosmosMongoDB'
  params: {
    cosmosMongoDBInfo: cosmosMongoDBInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.cosmosMongoDB
  }
}
