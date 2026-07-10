using 'functions.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
var location = 'eastus'
param baseName = 'chattcu'
var lock = 'CanNotDelete'
param apimServiceName = 'apim-tcu-ai'
param logWorskpaceName = '${abbrs.operationalInsightsWorkspaces}${baseName}'
param applicationInsightsName = '${abbrs.insightsComponents}${baseName}'
param vnetInfo = {
  name: 'vnet-IA-prod-eastus-001'
  rg: 'rg-IA-prod-vnet-eastus'
  defaultSubnet: {
    name: '${abbrs.networkVirtualNetworksSubnets}${baseName}'
    addressPrefix: '172.24.86.0/27'
    caeAddressPrefix: '172.24.86.64/26'
    caeRouteTableId: 'rt-apim-tcu-ai'
  }
}
param stgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}chattcu'
  location: location
  enablePublicNetworkAccess: false
  lock: lock
}
param acrInfo = {
  name: '${abbrs.containerRegistryRegistries}chattcu'
  location: location
  lock: lock
  networkRuleAction: 'Allow'
}
param containerAppsEnvInfo = {
  name: '${abbrs.appManagedEnvironments}${baseName}'
  location: location
  lock: lock
  mtls: true
  workloadProfiles: [
    {
      name: 'wl-e4'
      workloadProfileType: 'E4'
      minimumCount: 5
      maximumCount: 12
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
  name: '${abbrs.storageStorageAccounts}func${baseName}'
  location: location
  funcAppNames: [
    funcApps[0].name
    funcApps[1].name
  ]
  lock: lock
}

param functionAppInfoList = [
  {
    name: funcApps[0].name
    location: location
    funcStorageAccountName: funcStgAccountInfo.name
    linuxFxVersion: 'DOCKER|${funcApps[0].image}'
    workloadProfileName: 'wl-e4'
    functionAppScaleLimit: 20
    minimumElasticInstanceCount: 3
    appStorageAccountName: stgAccountInfo.name
    acrName: acrInfo.name
    lock: lock
    memory: '16Gi'
  }
  {
    name: funcApps[1].name
    location: location
    funcStorageAccountName: funcStgAccountInfo.name
    linuxFxVersion: 'DOCKER|${funcApps[1].image}'
    workloadProfileName: 'wl-e4'
    functionAppScaleLimit: 20
    minimumElasticInstanceCount: 3
    appStorageAccountName: stgAccountInfo.name
    acrName: acrInfo.name
    lock: lock
    memory: '16Gi'
  }
]
