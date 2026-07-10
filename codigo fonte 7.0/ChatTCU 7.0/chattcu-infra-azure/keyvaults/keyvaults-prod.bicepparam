using 'keyvaults.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
var location = 'eastus'
param baseName = 'chattcu'
var lock = 'CanNotDelete'
param apimServiceName = 'apim-tcu-ai'
param logWorskpaceName = '${abbrs.operationalInsightsWorkspaces}${baseName}'
param applicationInsightsName = '${abbrs.insightsComponents}${baseName}'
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
param keyVaultInfo = {
  location: location
  name: '${abbrs.keyVaultVaults}${baseName}-prod'
  enableSoftDelete: true
  softDeleteRetentionInDays: 7
  skuName: 'standard'
  skuFamily: 'A'
  enableRbacAuthorization: true
  enablePublicNetworkAccess: false
  lock: lock
  roleAssignments: [
    {
      principalId: '7e4494f4-2b36-4845-853a-f4e5d8dd4071' // chattcu-aad Enterprise Application
      principalType: 'ServicePrincipal'
      roleDefinitionIdOrName: '4633458b-17de-408a-b874-0445c86b69e6' // Key Vault Secrets User
    }
    {
      principalId: '15b61180-9250-4dc7-929d-bc75b5b96f29' // chattcu-homol Enterprise Application
      principalType: 'ServicePrincipal'
      roleDefinitionIdOrName: '4633458b-17de-408a-b874-0445c86b69e6' // Key Vault Secrets User
    }
    {
      principalId: '56571907-dbb3-490e-8cfa-d3aeffb10dd8' // NIA-Servidores
      principalType: 'Group'
      roleDefinitionIdOrName: '00482a5a-887f-4fb3-b363-3b7fe8e74483' // Key Vault Administrator
    }
  ]
}
param apimOpenAISubsInfo = {
  rgName: 'rg-apim-tcu-ai'
  apimServiceName: 'apim-tcu-ai'
  name: '${baseName}-openai'
  productName: 'azure-openai'
  displayName: '${baseName}-openai'
}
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

    publicNetworkAccess: 'Enabled'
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
param stgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}chattcu'
  location: location
  enablePublicNetworkAccess: false
  lock: lock
}






