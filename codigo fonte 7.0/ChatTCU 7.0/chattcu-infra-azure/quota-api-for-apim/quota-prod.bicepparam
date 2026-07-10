using 'quota.bicep'
var abbrs = loadJsonContent('../abbreviations.json')
param subscriptionid = '824673c6-1bdd-4103-9f5b-dc6889d23172'
param projectnamingconvention = 'quota-prod'
param location = 'East US'
param contactemail = 'selmison.miranda@tcu.gov.br'
param apimrg = 'rg-apim-tcu-ai'
param apimname = 'apim-tcu-ai'
param baseName = 'chattcu'
param logWorskpaceRG = 'rg-chattcu'
param applicationInsightsName = 'appi-chattcu'
param redisCacheName = '${projectnamingconvention}rediscache'

var lock = 'NotSpecified'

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

param stgAccountQuotaAppInfo = {
  name: toLower(replace('${projectnamingconvention}quotaappsto', '-', ''))
  location: location
  enablePublicNetworkAccess: true
  lock: lock
}

param stgAccountTokenizerAppInfo = {
  name: toLower(replace('${projectnamingconvention}tokenizersto', '-', ''))
  location: location
  enablePublicNetworkAccess: true
  lock: lock
}

param stgAccountStorageSolutionInfo = {
  name: toLower(replace('${projectnamingconvention}gatewaytablesto', '-', ''))
  location: location
  enablePublicNetworkAccess: true
  lock: lock
}

param AppServicePlanWindowsInfo = {
  appServicePlanName: '${projectnamingconvention}-asp-win-1'
  location: location
  sku: 'Y1'
  kind: 'functionapp'
}

param FunctionApp2WindowsInfo = {
  location: location
  appInsightsLocation: location
  functionAppName: '${projectnamingconvention}-quota-func-1'
  hostingPlanName: AppServicePlanWindowsInfo.appServicePlanName
  applicationInsightsName: applicationInsightsName
  storageAccountName: stgAccountQuotaAppInfo.name
  functionWorkerRuntime: 'dotnet'
  functionName: 'quota-api'
}

param FunctionApp2LinuxInfo = {
  location: location
  appInsightsLocation: location
  functionAppName: '${projectnamingconvention}-tokenizer-func-1'
  hostingPlanName: AppServicePlanLinuxInfo.appServicePlanName
  applicationInsightsName: applicationInsightsName
  storageAccountName: stgAccountTokenizerAppInfo.name
  functionWorkerRuntime: 'python'
  functionName: 'tokenizer'
}

param AppServicePlanLinuxInfo = {
  appServicePlanName: '${projectnamingconvention}-asp-linux-1'
  location: location
  sku: 'B1'
  kind: 'linux'
}
