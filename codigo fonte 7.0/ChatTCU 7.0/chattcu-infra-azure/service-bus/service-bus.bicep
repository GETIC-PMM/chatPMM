param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param contactemail string
param baseName string
param location string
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
param keyVaultName string
import { ContainerAppsEnvInfoType } from '../modules/types.bicep'
@description('Container Apps Env Info')
param containerAppsEnvInfo ContainerAppsEnvInfoType
import { ACRInfoType } from '../modules/types.bicep'
@description('Azure Container Registry Info')
param acrInfo ACRInfoType
import { serviceBusNamespaceInfoType } from '../modules/types.bicep'
@description('Azure Service Bus Namespace Info')
param serviceBusNamespaceInfo serviceBusNamespaceInfoType
import { serviceBusQueuesListType } from '../modules/types.bicep'
@description('Azure Service Bus Queues Info')
param serviceBusQueuesList serviceBusQueuesListType[]
import {ContainerInfoType} from '../modules/types.bicep'
param ResumosContainerInfo ContainerInfoType
param TrechosContainerInfo ContainerInfoType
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

module azureServiceBus '../modules/service-bus.bicep' = {
  name: 'azureServiceBus'
  scope: rg
  params: {
    location: location
    serviceBusNamespaceInfo: serviceBusNamespaceInfo
    serviceBusQueues: serviceBusQueuesList
    tags: tags
  }
}

var containerAppsid = {
  environmentId: containerAppsEnv.outputs.id
  managedEnvironmentId: containerAppsEnv.outputs.id
}
var resumosProperties = union(ResumosContainerInfo.properties, containerAppsid)

module ResumosContainer '../modules/container-app.bicep' = {
  name: 'resumos'
  scope: rg
  params: {
    location: location
    name: ResumosContainerInfo.name
    properties: resumosProperties
    tags: tags
  }
}

module ResumosKeyVaultAccess '../modules/key_vault_access_policies.bicep' = {
  name: 'ResumosKeyVaultAccess'
  scope: rg
  params: {
    keyVaultName: keyVaultName
    objectId: ResumosContainer.outputs.ManagedIdentity
  }
}

module ResumosServiceBusAssign '../modules/service-bus-role-assignment.bicep' = {
  name: 'ResumosServiceBusAssign'
  scope: rg
  params: {
    principalId: ResumosContainer.outputs.ManagedIdentity
    role: 'Owner'
    serviceBusName: serviceBusNamespaceInfo.name
  }
}

var trechosProperties = union(TrechosContainerInfo.properties, containerAppsid)
module TrechosContainer '../modules/container-app.bicep' = {
  name: 'trechos'
  scope: rg
  params: {
    location: location
    name: TrechosContainerInfo.name
    properties: trechosProperties
    tags: tags
  }
}

module TrechosKeyVaultAccess '../modules/key_vault_access_policies.bicep' = {
  name: 'TrechosKeyVaultAccess'
  scope: rg
  params: {
    keyVaultName: keyVaultName
    objectId: TrechosContainer.outputs.ManagedIdentity
  }
}

module TrechosServiceBusAssign '../modules/service-bus-role-assignment.bicep' = {
  name: 'TrechosServiceBusAssign'
  scope: rg
  params: {
    principalId: TrechosContainer.outputs.ManagedIdentity
    role: 'Owner'
    serviceBusName: serviceBusNamespaceInfo.name
  }
}
