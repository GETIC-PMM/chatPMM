param tags object = {
  Resource     : 'Open AI Quota Function'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param projectnamingconvention string
param location string
param contactemail string
param logWorskpaceRG string
param subscriptionid string
param applicationInsightsName string
param apimrg string
param apimname string
param baseName string
targetScope = 'subscription'

import { StorageAccountInfoType } from '../modules/types.bicep'
@description('Storage Account Info')
param stgAccountQuotaAppInfo StorageAccountInfoType
param stgAccountTokenizerAppInfo StorageAccountInfoType
param stgAccountStorageSolutionInfo StorageAccountInfoType
import { FunctionApp2Type } from '../modules/types.bicep'
import { AppServicePlanInfoType } from '../modules/types.bicep'
param AppServicePlanWindowsInfo AppServicePlanInfoType
param AppServicePlanLinuxInfo AppServicePlanInfoType
param vnetInfo object
param redisCacheName string
var vnetRGName = vnetInfo.rg
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'

var peGroupIds = {
  acr: 'registry'
  aiSearch: 'searchService'
  cognitiveServices: 'account'
  cosmosMongoDB: 'MongoDB'
  keyVault: 'vault'
  stgAccount: 'blob'
}

resource rg 'microsoft.resources/resourcegroups@2024-07-01' = {
  name: '${projectnamingconvention}-rg'
  location: location
  tags: tags
}

module stgAccountQuotaApp '../modules/storage_account.bicep' = {
  scope: rg
  name: stgAccountQuotaAppInfo.name
  params: {
    stgAccountInfo: stgAccountQuotaAppInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.stgAccount
    tags: tags
  }
}

module stgAccountTokenizerApp '../modules/storage_account.bicep' = {
  scope: rg
  name: stgAccountTokenizerAppInfo.name
  params: {
    stgAccountInfo: stgAccountTokenizerAppInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.stgAccount
    tags: tags
  }
}

resource rgLaw 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: logWorskpaceRG
}

resource applicationInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: applicationInsightsName
  scope: rgLaw
}

module appServicePlanWindows '../modules/app_service_plan.bicep' = {
  scope: rg
  name: AppServicePlanWindowsInfo.appServicePlanName
  params: {
    appServicePlanName: AppServicePlanWindowsInfo.appServicePlanName
    location: AppServicePlanWindowsInfo.location
    sku: AppServicePlanWindowsInfo.sku
    kind: AppServicePlanWindowsInfo.kind
  }
}

module appServicePlanLinux '../modules/app_service_plan.bicep' = {
  scope: rg
  name: AppServicePlanLinuxInfo.appServicePlanName
  params: {
    appServicePlanName: AppServicePlanLinuxInfo.appServicePlanName
    location: AppServicePlanLinuxInfo.location
    sku: AppServicePlanLinuxInfo.sku
    kind: AppServicePlanLinuxInfo.kind
  }
}
module AzureRedisCache '../modules/redis.bicep' = {
  name: '${projectnamingconvention}rediscache'
  scope: rg
  params: {
    redisCacheCapacity: 0
    redisCacheName: redisCacheName
    tags: tags
  }
}
param FunctionApp2WindowsInfo FunctionApp2Type

module FunctionApp2Windows '../modules/function_app2.bicep' = {
  name: FunctionApp2WindowsInfo.functionAppName
  scope: rg
  params: {
    applicationInsights: applicationInsights
    hostingPlan: appServicePlanWindows.outputs.hostingPlan
    storageAccountKeys: stgAccountQuotaApp.outputs.AccountKeys
    FunctionApp2Info: FunctionApp2WindowsInfo
    tags: tags
    appSettingsCustom: [
      {
        name: 'TokenizerURL'
        value: 'https://${FunctionApp2Linux.outputs.FunctionDefaultHostname}'
      }
      {
        name: 'TokenizerKey'
        value: FunctionApp2Linux.outputs.FunctionPrimaryKey
      }
      {
        name: 'RedisInstance'
        value: AzureRedisCache.outputs.redisCacheName
      }
      {
        name: 'TableName'
        value: stgAccountkvTable.outputs.name
      }

    ]
    connectionStringCustom: [
      {
        connectionString: '${AzureRedisCache.outputs.redisCacheName}.redis.cache.windows.net,abortConnect=false,ssl=true,password=${AzureRedisCache.outputs.redisCacheKey}'
        name: 'RedisConn'
        type: 'Custom'
      }
      {
        connectionString: stgAccountStorageSolution.outputs.StorageConn
        name: 'StorageConn'
        type: 'Custom'
      }
    ]
  }
}

param FunctionApp2LinuxInfo FunctionApp2Type

module FunctionApp2Linux '../modules/function_app2.bicep' = {
  name: FunctionApp2LinuxInfo.functionAppName
  scope: rg
  params: {
    FunctionApp2Info: FunctionApp2LinuxInfo
    applicationInsights: applicationInsights
    hostingPlan: appServicePlanLinux.outputs.hostingPlan
    storageAccountKeys: stgAccountTokenizerApp.outputs.AccountKeys
    tags: tags
  }
}

module stgAccountStorageSolution '../modules/storage_account.bicep' = {
  scope: rg
  name: stgAccountStorageSolutionInfo.name
  params: {
    stgAccountInfo: stgAccountStorageSolutionInfo
    vnetRGName: vnetRGName
    subnetRef: subnetRef
    peGroupId: peGroupIds.stgAccount
    tags: tags
  }
}

module stgAccountkvTable '../modules/storage_table.bicep' = {
  scope: rg
  name: 'AIKeyValueStore'
  params: {
    StorageAccountName: stgAccountStorageSolution.outputs.name
  }
}

