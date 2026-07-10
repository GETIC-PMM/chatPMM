using 'network.bicep'
param contactemail = 'selmison.miranda@tcu.gov.br'
var abbrs = loadJsonContent('../abbreviations.json')
param location = 'eastus'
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
