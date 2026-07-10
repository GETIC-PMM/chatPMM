using 'functions.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
var location = 'eastus'
param baseName = 'chattcu-dev'
var lock = 'NotSpecified'
var baseNameWithoutHifen = 'chattcudev'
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
var funcApps = [
  {
    name: '${abbrs.webSitesFunctions}${baseName}-01'
    image: '${acrInfo.name}.azurecr.io/resumo:latest'
  }
  {
    name: '${abbrs.webSitesFunctions}${baseName}-02'
    image: '${acrInfo.name}.azurecr.io/trechos:latest'
  }
]
param funcStgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}func${baseNameWithoutHifen}'
  location: location
  funcAppNames: [
    funcApps[0].name
    funcApps[1].name
  ]
  lock: lock
}
param stgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}chattcudev'
  location: location
  enablePublicNetworkAccess: false
  lock: lock
}
param functionAppInfoList = [
  {
    name: funcApps[0].name
    location: location
    funcStorageAccountName: funcStgAccountInfo.name
    linuxFxVersion: 'DOCKER|${funcApps[0].image}'
    workloadProfileName: 'Consumption'
    functionAppScaleLimit: 10
    minimumElasticInstanceCount: 0
    appStorageAccountName: stgAccountInfo.name
    acrName: acrInfo.name
    lock: lock
    memory: '4Gi'
  }
  {
    name: funcApps[1].name
    location: location
    funcStorageAccountName: funcStgAccountInfo.name
    linuxFxVersion: 'DOCKER|${funcApps[1].image}'
    workloadProfileName: 'Consumption'
    functionAppScaleLimit: 10
    minimumElasticInstanceCount: 0
    appStorageAccountName: stgAccountInfo.name
    acrName: acrInfo.name
    lock: lock
    memory: '4Gi'
  }
]
