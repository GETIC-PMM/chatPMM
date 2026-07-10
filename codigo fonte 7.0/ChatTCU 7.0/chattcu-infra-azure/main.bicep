targetScope = 'subscription'

var abbrs = loadJsonContent('./abbreviations.json')

param location string = 'eastus'

param tags object = {
  Projeto: 'NIA - chattcu'
  source: 'https://git.tcu.gov.br/nucleo-ia/openai-azure-service'
}

param baseName string
param NotDev bool

@description('Virtual Network Info')
param vnetInfo object
var vnetRGName = vnetInfo.rg
var vnetName = vnetInfo.name

import { ACRInfoType } from 'modules/types.bicep'
@description('Azure Container Registry Info')
param acrInfo ACRInfoType

import { ACRTasksType } from 'modules/types.bicep'
@description('Azure Container Registry Tasks Info')
param acrTasks ACRTasksType

import { AISearchInfoType } from 'modules/types.bicep'
@description('AI Search Info List')
param aiSearchInfoList AISearchInfoType[]

import { ApimOpenAISubsInfoType } from 'modules/types.bicep'
@description('Apim OpenAI Subscriptions Info')
param apimOpenAISubsInfo ApimOpenAISubsInfoType

import { CosmosMongoDBInfoType } from 'modules/types.bicep'
@description('Comos MongoDB Info')
param cosmosMongoDBInfo CosmosMongoDBInfoType

import { KeyVaultInfoType } from 'modules/types.bicep'
@description('Key Vault Info')
param keyVaultInfo KeyVaultInfoType

import { StorageAccountInfoType } from 'modules/types.bicep'
@description('Storage Account Info')
param stgAccountInfo StorageAccountInfoType

import { FuncStorageAccountInfoType } from 'modules/types.bicep'
@description('Function App Storage Account Info')
param funcStgAccountInfo FuncStorageAccountInfoType

import { ContainerAppsEnvInfoType } from 'modules/types.bicep'
@description('Container Apps Env Info')
param containerAppsEnvInfo ContainerAppsEnvInfoType

import { FunctionAppInfoType } from 'modules/types.bicep'
@description('Function App Info')
param functionAppInfoList FunctionAppInfoType[]

var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'

param rgLocation string = 'brazilsouth'
resource rg 'microsoft.resources/resourcegroups@2024-07-01' = {
  name: '${abbrs.resourcesResourceGroups}${baseName}'
  location: rgLocation
  tags: tags
}

var defaultRouteTableName = '${abbrs.networkRouteTables}default-${baseName}'

module logAnalyticsWorkspace 'modules/log_workspace.bicep' = {
  scope: rg
  name: '${abbrs.operationalInsightsWorkspaces}${baseName}'
  params: {
    logWorskpaceName: '${abbrs.operationalInsightsWorkspaces}${baseName}'
    applicationInsightsName: '${abbrs.insightsComponents}${baseName}'
    location: location
  }
}

module network 'modules/network.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: vnetInfo.name
  params: {
    location: location
    vnetName: vnetName
    defaultRouteTableName: defaultRouteTableName
    subnetInfo: vnetInfo.defaultSubnet
  }
}

var peGroupIds = {
  // https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns
  // https://learn.microsoft.com/en-us/azure/private-link/manage-private-endpoint?tabs=manage-private-link-cli#determine-groupid-and-membername
  // https://learn.microsoft.com/en-us/azure/cosmos-db/how-to-configure-private-endpoints#private-zone-name-mapping
  acr: 'registry'
  aiSearch: 'searchService'
  cognitiveServices: 'account'
  cosmosMongoDB: 'MongoDB'
  keyVault: 'vault'
  stgAccount: 'blob'
}

module acrService 'modules/acr.bicep' = {
  scope: rg
  name: acrInfo.name
  params: {
    acrInfo: acrInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.acr
  }
}

module purgeTask 'modules/acr-task.bicep' = {
  scope: rg
  name: acrTasks.name
  params: {
    acrInfo: {
      name: acrInfo.name
      location: acrInfo.location
      lock: acrInfo.lock
      networkRuleAction: acrInfo.networkRuleAction 
    }
    acrTasks: {
      name: acrTasks.name
      location: acrTasks.location
    }
  }
}

module aiSearchService 'modules/ai_search.bicep' = [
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

module cosmosMongoDB 'modules/cosmos_mongodb.bicep' = {
  scope: rg
  name: 'cosmosMongoDB'
  params: {
    cosmosMongoDBInfo: cosmosMongoDBInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.cosmosMongoDB
  }
}

resource rgApim 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: apimOpenAISubsInfo.rgName
}

module apimOpenAISubs 'modules/apim_subs.bicep' = {
  scope: rgApim
  name: 'apimOpenAISubs'
  params: {
    apimOpenAISubsInfo: apimOpenAISubsInfo
  }
}

module keyVault 'modules/key_vault.bicep' = {
  scope: rg
  name: 'keyVaut'
  params: {
    keyVaultInfo: keyVaultInfo
    cosmosMongoDBName: cosmosMongoDBInfo.name
    aiSearchInfoList: aiSearchInfoList
    stgAccountName: stgAccountInfo.name
    appiName: logAnalyticsWorkspace.outputs.applicationInsightsName
    apimOpenAISubsID: apimOpenAISubs.outputs.id
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.keyVault
  }
}

module stgAccount 'modules/storage_account.bicep' = {
  scope: rg
  name: stgAccountInfo.name
  params: {
    stgAccountInfo: stgAccountInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.stgAccount
    tags: tags
  }
}

module funcStgAccount 'modules/func_storage_account.bicep' = {
  scope: rg
  name: funcStgAccountInfo.name
  params: {
    funcStgAccountInfo: funcStgAccountInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
  }
}

module containerAppsEnv 'modules/container_apps_env.bicep' = {
  scope: rg
  name: containerAppsEnvInfo.name
  params: {
    containerAppsEnvInfo: containerAppsEnvInfo
    infrastructureSubnetId: network.outputs.subnetCaeIntegrationId
    logAnalyticsWorkspaceName: logAnalyticsWorkspace.outputs.logWorskpaceName
    applicationInsightsName: logAnalyticsWorkspace.outputs.applicationInsightsName
  }
}

module functionApp 'modules/function_app.bicep' = [
  for functionAppInfo in (functionAppInfoList ?? []): {
    scope: rg
    name: functionAppInfo.name
    dependsOn: [
      acrService
    ]
    params: {
      functionAppInfo: functionAppInfo
      apimOpenAISubsID: apimOpenAISubs.outputs.id
      containerAppsEnvId: containerAppsEnv.outputs.id
      logAnalyticsWorkspaceName: logAnalyticsWorkspace.outputs.logWorskpaceName
      applicationInsightsName: logAnalyticsWorkspace.outputs.applicationInsightsName
    }
  }
]
