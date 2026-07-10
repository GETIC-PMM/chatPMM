using 'keyvaults.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
var location = 'eastus'
param baseName = 'chattcu-dev'
var lock = 'NotSpecified'
var baseNameWithoutHifen = 'chattcudev'
param apimServiceName = 'apim-tcu-ai-dev'
param logWorskpaceName = '${abbrs.operationalInsightsWorkspaces}${baseName}'
param applicationInsightsName = '${abbrs.insightsComponents}${baseName}'
param keyVaultInfo = {
  location: location
  name: '${abbrs.keyVaultVaults}${baseName}'
  enableSoftDelete: true
  softDeleteRetentionInDays: 7
  skuName: 'standard'
  skuFamily: 'A'
  enableRbacAuthorization: true
  enablePublicNetworkAccess: true
  lock: lock
  roleAssignments: []
}
param apimOpenAISubsInfo = {
  rgName: 'rg-apim-tcu-ai-dev'
  apimServiceName: 'apim-tcu-ai-dev'
  displayName: '${baseName}-openai'
  productName: 'azure-openai'
  name: '6661c3924634611990d0ef8c'
}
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
param cosmosMongoDBInfo = {
  name: '${abbrs.documentDBDatabaseAccounts}${baseName}'
  location: location
  lock: lock
  properties: {
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
    minimalTlsVersion: 'Tls12'
    apiProperties: { serverVersion: '4.2' }
    databaseAccountOfferType: 'Standard'
    analyticalStorageConfiguration: { schemaType: 'FullFidelity' }
    capabilities: [{ name: 'EnableMongo' }]
    configurationOverrides: {
      EnableBsonSchema: 'True'
      EnablePerRegionPerPartitionAutoscaleOptIn: 'True'
    }
    defaultIdentity: 'FirstPartyIdentity'

    // publicNetworkAccess: 'Disabled'
    // This grants access from Azure Portal and enables portal features such as Data Explorer for all APIs.
    publicNetworkAccess: 'Enabled'
    ipRules: [
      { ipAddressOrRange: '177.125.251.206' }
      { ipAddressOrRange: '187.36.170.142' }
      { ipAddressOrRange: '138.186.98.210' }
      { ipAddressOrRange: '104.42.195.92' }
      { ipAddressOrRange: '40.76.54.131' }
      { ipAddressOrRange: '52.176.6.30' }
      { ipAddressOrRange: '52.169.50.45' }
      { ipAddressOrRange: '52.187.184.26' }
      { ipAddressOrRange: '13.88.56.148' }
      { ipAddressOrRange: '40.91.218.243' }
      { ipAddressOrRange: '13.91.105.215' }
      { ipAddressOrRange: '4.210.172.107' }
      { ipAddressOrRange: '40.80.152.199' }
      { ipAddressOrRange: '13.95.130.121' }
      { ipAddressOrRange: '20.245.81.54' }
      { ipAddressOrRange: '40.118.23.126' }
    ]
    sqlEndpoint: 'https://cosmos-chattcu-dev.documents.azure.com:443/'
  }
}
param aiSearchInfoList = [
  {
    location: location
    type: 'docs'
    name: '${abbrs.searchSearchServices}${baseName}'
    skuName: 'standard'
    partitionCount: 1
    replicaCount: 1
    enablePublicNetworkAccess: false
    semanticSearch: 'standard'
    lock: lock
    roleAssignments: []
  }
]

param stgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}chattcudev'
  location: location
  enablePublicNetworkAccess: false
  lock: lock
}
