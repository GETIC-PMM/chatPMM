import { StorageAccountInfoType } from 'types.bicep'
@description('Storage Account Info')
param stgAccountInfo StorageAccountInfoType

param tags object

@allowed([
  'Cool'
  'Hot'
  'Premium'
])
param accessTier string = 'Hot'
param allowBlobPublicAccess bool = false
param allowCrossTenantReplication bool = true
param allowSharedKeyAccess bool = true
param containers array = []
param defaultToOAuthAuthentication bool = false
@allowed(['AzureDnsZone', 'Standard'])
param dnsEndpointType string = 'Standard'
param kind string = 'StorageV2'
param minimumTlsVersion string = 'TLS1_2'
param networkAcls object = {
  bypass: 'AzureServices'
  defaultAction: 'Allow'
}
param sku object = { name: 'Standard_LRS' }

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('VNet Resource Group Name')
param vnetRGName string
@description('Private endpoint')
param peGroupId string

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: stgAccountInfo.name
  location: stgAccountInfo.location
  tags: empty(tags) ? {} : tags
  kind: kind
  sku: sku
  properties: {
    accessTier: accessTier
    allowBlobPublicAccess: allowBlobPublicAccess
    allowCrossTenantReplication: allowCrossTenantReplication
    allowSharedKeyAccess: allowSharedKeyAccess
    defaultToOAuthAuthentication: defaultToOAuthAuthentication
    dnsEndpointType: dnsEndpointType
    minimumTlsVersion: minimumTlsVersion
    networkAcls: networkAcls
    publicNetworkAccess: stgAccountInfo.enablePublicNetworkAccess ? 'Enabled' : 'Disabled'
  }

  resource blobServices 'blobServices' = if (!empty(containers)) {
    name: 'default'
    properties: {
      containerDeleteRetentionPolicy: {
        enabled: true
        days: 30
      }
      deleteRetentionPolicy: {
        allowPermanentDelete: false
        enabled: true
        days: 30
      }
    }
    resource container 'containers' = [
      for container in containers: {
        name: container.name
        properties: {
          publicAccess: contains(container, 'publicAccess') ? container.publicAccess : 'None'
        }
      }
    ]
  }
}

module prvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: 'pe-${stgAccountInfo.name}'
  params: {
    location: stgAccountInfo.location
    name: 'pe-${stgAccountInfo.name}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: storage.id
  }
}

resource stgAccountLock 'Microsoft.Authorization/locks@2020-05-01' = if (stgAccountInfo.lock != 'NotSpecified') {
  name: '${stgAccountInfo.name}-lock'
  scope: storage
  properties: {
    level: stgAccountInfo.lock
    notes: stgAccountInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

output id string = storage.id
output name string = storage.name
output primaryEndpoints object = storage.properties.primaryEndpoints
output AccountKeys string = storage.listKeys().keys[0].value
output StorageConn string = 'DefaultEndpointsProtocol=https;AccountName=${storage.name};EndpointSuffix=${environment().suffixes.storage};AccountKey=${listKeys(storage.id, storage.apiVersion).keys[0].value}'
