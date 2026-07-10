using 'main.bicep'

var abbrs = loadJsonContent('./abbreviations.json')

var env = 'prod'
var lock = 'CanNotDelete'

param location = 'eastus'
param baseName = 'chattcu'
param NotDev = true

param acrInfo = {
  name: '${abbrs.containerRegistryRegistries}chattcu'
  location: location
  lock: lock
  networkRuleAction: 'Deny'
}

param acrTasks = {
  name: 'purgeTask'
  location: location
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

    publicNetworkAccess: 'Disabled'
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
    sqlEndpoint: 'https://cosmos-chattcu.documents.azure.com:443/'
  }
}

param stgAccountInfo = {
  name: '${abbrs.storageStorageAccounts}chattcu'
  location: location
  enablePublicNetworkAccess: false
  lock: lock
}

param apimOpenAISubsInfo = {
  rgName: 'rg-apim-tcu-ai'
  apimServiceName: 'apim-tcu-ai'
  name: '${baseName}-openai'
  productName: 'azure-openai'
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

param vnetInfo = {
  name: 'vnet-IA-${env}-eastus-001'
  rg: 'rg-IA-${env}-vnet-eastus'
  defaultSubnet: {
    name: '${abbrs.networkVirtualNetworksSubnets}${baseName}'
    addressPrefix: '172.24.86.0/27'
    caeAddressPrefix: '172.24.86.64/26'
    caeRouteTableId: 'rt-apim-tcu-ai'
  }
}
