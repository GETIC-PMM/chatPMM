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
import { StorageAccountInfoType } from '../modules/types.bicep'
@description('Storage Account Info')
param stgAccountInfo StorageAccountInfoType
import { FuncStorageAccountInfoType } from '../modules/types.bicep'
@description('Function App Storage Account Info')
param funcStgAccountInfo FuncStorageAccountInfoType
import { ContainerAppsEnvInfoType } from '../modules/types.bicep'
@description('Container Apps Env Info')
param containerAppsEnvInfo ContainerAppsEnvInfoType
import { FunctionAppInfoType } from '../modules/types.bicep'
@description('Function App Info')
param functionAppInfoList FunctionAppInfoType[]
import { ACRInfoType } from '../modules/types.bicep'
@description('Azure Container Registry Info')
param acrInfo ACRInfoType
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
  name: 'rg-${apimServiceName}'
}

module stgAccount '../modules/storage_account.bicep' = {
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

module acrService '../modules/acr.bicep' = {
  scope: rg
  name: acrInfo.name
  params: {
    acrInfo: acrInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.acr
  }
}

module funcStgAccount '../modules/func_storage_account.bicep' = {
  scope: rg
  name: funcStgAccountInfo.name
  params: {
    funcStgAccountInfo: funcStgAccountInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
  }
}
resource vnet 'Microsoft.Network/virtualNetworks@2024-01-01' existing = {
  name: vnetName
  scope: resourceGroup(vnetRGName)
}
resource subnetCaeIntegration 'Microsoft.Network/virtualNetworks/subnets@2024-01-01' existing = {
  parent: vnet
  name: '${vnetInfo.defaultSubnet.name}-${abbrs.appManagedEnvironments}integration'
}

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logWorskpaceName
  scope: rg
}
resource applicationInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: applicationInsightsName
  scope: rg
}
module containerAppsEnv '../modules/container_apps_env.bicep' = {
  scope: rg
  name: containerAppsEnvInfo.name
  params: {
    containerAppsEnvInfo: containerAppsEnvInfo
    infrastructureSubnetId: subnetCaeIntegration.id
    logAnalyticsWorkspaceName: logAnalyticsWorkspace.name
    applicationInsightsName: applicationInsights.name
  }
}
resource apimService 'Microsoft.ApiManagement/service@2024-05-01' existing = {
  name: apimServiceName
  scope: rgApim
}
resource apimOpenAISubs 'Microsoft.ApiManagement/service/subscriptions@2024-05-01' existing = {
  name: '${baseName}-openai'
  parent: apimService
}

module functionApp '../modules/function_app.bicep' = [
  for functionAppInfo in (functionAppInfoList ?? []): {
    scope: rg
    name: functionAppInfo.name
    dependsOn: [
      acrService
    ]
    params: {
      functionAppInfo: functionAppInfo
      apimOpenAISubsID: apimOpenAISubs.id
      containerAppsEnvId: containerAppsEnv.outputs.id
      logAnalyticsWorkspaceName: logAnalyticsWorkspace.name
      applicationInsightsName: applicationInsights.name
    }
  }
]
