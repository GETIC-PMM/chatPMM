@description('Name of the App Service Plan')
param appSvcPlanName string

@description('Web App name must be unique DNS name worldwide')
param webAppName string

@description('Location for all resources.')
param location string = resourceGroup().location

@description('ID of the Virtual network and subnet to be joined by Regional VENT Integration')
param vnetIntegrationID string
//
// https://azure.microsoft.com/en-us/pricing/details/app-service/linux/
//
@description('SKU name')
param skuName string = 'B2'

// @description('SKU size')
// param skuSize string = 'B2'

// @description('SKU family')
// param skuFamily string = 'B2'

// @description('Pricing Tier')
// param skuTier string = 'Basic'

resource serverFarm 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: appSvcPlanName
  location: location
  sku: {
    name: skuName
    capacity: 1
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

resource webAppBackend 'Microsoft.Web/sites@2023-12-01' = {
  name: webAppName
  location: location
  kind: 'app,linux'
  properties: {
    serverFarmId: serverFarm.id
    httpsOnly: true
    virtualNetworkSubnetId: vnetIntegrationID
    enabled: true
    hostNamesDisabled: false
    scmSiteAlsoStopped: false
    siteConfig: {
      http20Enabled: true
      localMySqlEnabled: false
      netFrameworkVersion: 'v4.6'
      detailedErrorLoggingEnabled: true
      httpLoggingEnabled: true
      requestTracingEnabled: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      linuxFxVersion: 'python|3.11'
      appCommandLine: 'gunicorn --bind 0.0.0.0 --chdir src main:app'
      vnetRouteAllEnabled: true
    }
  }
}

resource ftpPolicyBackend 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2023-12-01' = {
  name: 'ftp'
  parent: webAppBackend
  properties: {
    allow: false
  }
}

resource scmPolicyBackend 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2023-12-01' = {
  name: 'scm'
  parent: webAppBackend
  properties: {
    allow: true
  }
}

//resource webAppSlotBackend 'Microsoft.Web/sites/slots@2022-03-01' = {
//  name: '${webAppName}/stage'
//  kind: 'app'
//  dependsOn: [
//    webAppBackend
//  ]
//  properties: {
//    serverFarmId: serverFarm.id
//    httpsOnly: true
//    siteConfig: {
//      detailedErrorLoggingEnabled: true
//      httpLoggingEnabled: true
//      requestTracingEnabled: true
//      ftpsState: 'Disabled'
//      minTlsVersion: '1.2'
//    }
//  }
//}
//
//resource ftpPolicySlotBackend 'Microsoft.Web/sites/slots/basicPublishingCredentialsPolicies@2022-03-01' = {
//  name: 'ftp'
//  location: location
//  kind: 'string'
//  parent: webAppSlotBackend
//  properties: {
//    allow: false
//  }
//}
//
//resource scmPolicySlotBackend 'Microsoft.Web/sites/slots/basicPublishingCredentialsPolicies@2022-03-01' = {
//  name: 'scm'
//  location: location
//  kind: 'string'
//  parent: webAppSlotBackend
//  properties: {
//    allow: false
//  }
//}

resource webAppBindingBackend 'Microsoft.Web/sites/hostNameBindings@2023-12-01' = {
  name: '${webAppBackend.name}.azurewebsites.net'
  parent: webAppBackend
  properties: {
    siteName: webAppBackend.name
    hostNameType: 'Verified'
  }
}

output id string = webAppBackend.id
