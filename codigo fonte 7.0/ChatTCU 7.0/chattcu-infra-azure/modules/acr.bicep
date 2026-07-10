import { ACRInfoType } from 'types.bicep'
@description('Azure Container Registry Info')
param acrInfo ACRInfoType

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('VNet Resource Group Name')
param vnetRGName string

@description('Private endpoint')
param peGroupId string

resource acrService 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' = {
  name: acrInfo.name
  location: acrInfo.location
  sku: {
    name: 'Premium'
  }
  properties: {
    publicNetworkAccess: 'Enabled'
    adminUserEnabled: true
    anonymousPullEnabled: false
    networkRuleSet: {
      defaultAction: acrInfo.networkRuleAction
      ipRules: [
        {
          action: 'Allow'
          value: '57.151.4.0/23'
        }
        {
          action: 'Allow'
          value: '13.89.2.193'
        }
        {
          action: 'Allow'
          value: '138.186.98.210'
        }
      ]      
    }
    dataEndpointEnabled: false
    encryption: {
      status: 'disabled'
    }
  }
}

module acrPrvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: 'pe-${acrInfo.name}'
  params: {
    location: acrInfo.location
    name: 'pe-${acrInfo.name}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: acrService.id
  }
}

resource acrLock 'Microsoft.Authorization/locks@2020-05-01' = if (acrInfo.lock != 'NotSpecified') {
  name: '${acrInfo.name}-lock'
  scope: acrService
  properties: {
    level: acrInfo.lock
    notes: acrInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}
