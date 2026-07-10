using 'databases.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
var location = 'eastus'
param baseName = 'chattcu'
var lock = 'CanNotDelete'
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
var aiSearchRoleAssignments = [
  {
    principalId: '56571907-dbb3-490e-8cfa-d3aeffb10dd8' // NIA-Servidores
    principalType: 'Group'
    roleDefinitionIdOrName: '8e3af657-a8ff-443c-a75c-2fe8c4bcb635' // Owner
  }
  {
    principalId: '56571907-dbb3-490e-8cfa-d3aeffb10dd8' // NIA-Servidores
    principalType: 'Group'
    roleDefinitionIdOrName: '8ebe5a00-799e-43f5-93ac-243d3dce84a7' // Search Index Data Contributor
  }
]
param aiSearchInfoList = [
  {
    location: location
    type: 'docs'
    name: '${abbrs.searchSearchServices}${baseName}-${location}-001'
    skuName: 'standard'
    partitionCount: 2
    replicaCount: 3
    enablePublicNetworkAccess: false
    semanticSearch: 'standard'
    lock: lock
    roleAssignments: aiSearchRoleAssignments
  }
  {
    location: location
    type: 'sistemas'
    name: '${abbrs.searchSearchServices}${baseName}-${location}-002'
    skuName: 'standard'
    partitionCount: 2
    replicaCount: 3
    enablePublicNetworkAccess: false
    semanticSearch: 'standard'
    lock: lock
    roleAssignments: aiSearchRoleAssignments
  }
]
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
    enablePartitionKeyMonitor: true
    defaultIdentity: 'FirstPartyIdentity'

    publicNetworkAccess: 'Enabled'
    // // This grants access from Azure Portal and enables portal features such as Data Explorer for all APIs.
    // publicNetworkAccess: 'Enabled'
    // ipRules: [
    //   { ipAddressOrRange: '104.42.195.92' }
    //   { ipAddressOrRange: '40.76.54.131' }
    //   { ipAddressOrRange: '52.176.6.30' }
    //   { ipAddressOrRange: '52.169.50.45' }
    //   { ipAddressOrRange: '52.187.184.26' }
    //   { ipAddressOrRange: '40.80.152.199' }
    //   { ipAddressOrRange: '13.95.130.121' }
    //   { ipAddressOrRange: '20.245.81.54' }
    //   { ipAddressOrRange: '40.118.23.126' }
    // ]
    ipRules: [
        {ipAddressOrRange: '138.186.96.210'}
        {ipAddressOrRange: '177.125.251.206'}
        {ipAddressOrRange: '187.36.170.142'}
        {ipAddressOrRange: '4.210.172.107'}
        {ipAddressOrRange: '13.88.56.148'}
        {ipAddressOrRange: '13.91.105.215'}
        {ipAddressOrRange: '13.95.130.121'}
        {ipAddressOrRange: '20.245.81.54'}
        {ipAddressOrRange: '40.80.152.199'}
        {ipAddressOrRange: '40.91.218.243'}
        {ipAddressOrRange: '40.118.23.126'}
    ]
    sqlEndpoint: 'https://cosmos-chattcu.documents.azure.com:443/'
  }
}
