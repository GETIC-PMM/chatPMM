import { ContainerAppsEnvInfoType } from 'types.bicep'
@description('Container Apps Env Info')
param containerAppsEnvInfo ContainerAppsEnvInfoType

@description('Resource ID of a subnet for infrastructure components')
param infrastructureSubnetId string

param logAnalyticsWorkspaceName string
param applicationInsightsName string

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
}

resource applicationInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: applicationInsightsName
}

resource containerAppsEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: containerAppsEnvInfo.name
  location: containerAppsEnvInfo.location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    workloadProfiles: concat(
      containerAppsEnvInfo.workloadProfiles ?? []
    )
    vnetConfiguration: {
      infrastructureSubnetId: infrastructureSubnetId
      internal: true
    }
    daprAIInstrumentationKey: applicationInsights.properties.InstrumentationKey
    appLogsConfiguration: {
      destination: 'azure-monitor'
      // destination: 'log-analytics'
      // logAnalyticsConfiguration: {
      //   customerId: logAnalyticsWorkspace.properties.customerId
      //   sharedKey: logAnalyticsWorkspace.listKeys().primarySharedKey
      // }
    }
    peerAuthentication: {
      mtls: {
        enabled: false
      }
    }
    peerTrafficConfiguration: {
      encryption: {
        enabled: false
      }
    }
  }
}

resource containerAppsEnvDiagSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: containerAppsEnv
  name: logAnalyticsWorkspaceName
  properties: {
    workspaceId: logAnalyticsWorkspace.id
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
      {
        categoryGroup: 'audit'
        enabled: false
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
  }
}

output id string = containerAppsEnv.id
