param location string = resourceGroup().location
param name string

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('Private endpoint')
param groupId string

param privateLinkServiceId string

resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-01-01' existing = {
  name: subnetRef
}

resource pe 'Microsoft.Network/privateEndpoints@2024-01-01' = {
  name: name
  location: location
  properties: {
    isIPv6EnabledPrivateEndpoint: false
    subnet: {
      id: subnet.id
    }
    customNetworkInterfaceName: '${name}-nic'
    privateLinkServiceConnections: [
      {
        name: name
        properties: {
          privateLinkServiceId: privateLinkServiceId
          groupIds: array(groupId)
        }
      }
    ]
  }
}
