param location string

@description('Virtual network name')
param vnetName string

@description('Default Route Table Name')
param defaultRouteTableName string

@description('Subnets info')
param subnetInfo object

resource vnet 'Microsoft.Network/virtualNetworks@2024-01-01' existing = {
  name: vnetName
}

resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-01-01' = {
  parent: vnet
  name: subnetInfo.name
  properties: {
    addressPrefix: subnetInfo.addressPrefix
    routeTable: {
      id: rtInternal.outputs.id
    }
    privateEndpointNetworkPolicies: 'Disabled'
    serviceEndpoints: [
      {
        service: 'Microsoft.Storage'
      }
    ]
  }
}

resource rtInternet 'Microsoft.Network/routeTables@2024-01-01' existing = {
  name: subnetInfo.caeRouteTableId
}
var abbrs = loadJsonContent('../abbreviations.json')
resource subnetCaeIntegration 'Microsoft.Network/virtualNetworks/subnets@2024-01-01' = {
  parent: vnet
  name: '${subnetInfo.name}-${abbrs.appManagedEnvironments}integration'
  properties: {
    // https://learn.microsoft.com/en-us/azure/app-service/configure-vnet-integration-enable#prerequisites
    addressPrefix: subnetInfo.caeAddressPrefix
    routeTable: {
      id: rtInternet.id
    }
    privateEndpointNetworkPolicies: 'Disabled'
    serviceEndpoints: [
      {
        service: 'Microsoft.Storage'
      }
    ]
    delegations: [
      {
        name: 'Microsoft.App/environments'
        properties: {
          serviceName: 'Microsoft.App/environments'
        }
      }
    ]
  }
}

module rtInternal 'route-table.bicep' = {
  name: defaultRouteTableName
  params: {
    location: location
    routeTableName: defaultRouteTableName
    routes: [
      {
        name: 'default'
        addressPrefix: '0.0.0.0/0'
        nextHopType: 'VirtualNetworkGateway'
      }
    ]
  }
}

output subnetId string = subnet.id
output subnetCaeIntegrationId string = subnetCaeIntegration.id
