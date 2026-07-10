import { azureOpenAIInfotype } from 'types.bicep'
param azureOpenAIInfo azureOpenAIInfotype
param aiServicesName string = Index.name
param tags object
param Index object
targetScope = 'resourceGroup'
@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('VNet Resource Group Name')
param vnetRGName string
@description('Private endpoint')
param peGroupId string

resource account 'Microsoft.CognitiveServices/accounts@2023-05-01' = {
  name: aiServicesName
  location: azureOpenAIInfo.location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: azureOpenAIInfo.sku
  }
  kind: 'OpenAI'
  properties: {
    customSubDomainName: aiServicesName
    publicNetworkAccess: azureOpenAIInfo.publicNetwork
    networkAcls: {
      bypass: 'AzureServices'
      defaultAction: 'Deny'
      virtualNetworkRules: [
          {
              id: Index.subnetRef
              ignoreMissingVnetServiceEndpoint: false
          }
      ]
    }
  }
}

resource deployments 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = [for DeploymentIndex in azureOpenAIInfo.Deployments:{
  parent: account
  name: DeploymentIndex.name
  properties: {
    currentCapacity: DeploymentIndex.currentCapacity
    model: {
      format: DeploymentIndex.modelFormat
      name: DeploymentIndex.modelName
      version: DeploymentIndex.modelVersion
    }
    raiPolicyName: DeploymentIndex.raiPolicyName
    versionUpgradeOption: DeploymentIndex.versionUpgradeOption
  }
  sku: {
    capacity: DeploymentIndex.skuCapacity
    name: DeploymentIndex.skuName
  }
  tags: tags
}]

module prvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(Index.rgPrvtEndpoint)
  name: 'pe-${aiServicesName}'
  params: {
    location: 'eastus'
    name: 'pe-${aiServicesName}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: account.id
  }
}

output azureOpenAIKey string = account.listKeys().keys[0].value

resource raiPolicies 'Microsoft.CognitiveServices/accounts/raiPolicies@2024-10-01' = {
  parent: account
  name: 'annotated_only'
  properties: {
    mode: 'Asynchronous_filter'
    basePolicyName: 'Microsoft.Default'
    type: 'UserManaged'
    contentFilters: [
      {
        name: 'hate'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Prompt'
      }
      {
        name: 'sexual'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Prompt'
      }
      {
        name: 'selfharm'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Prompt'
      }
      {
        name: 'violence'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Prompt'
      }
      {
        name: 'hate'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Completion'
      }
      {
        name: 'sexual'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Completion'
      }
      {
        name: 'selfharm'
        severityThreshold: 'Medium'
        blocking: true
        enabled: true
        source: 'Completion'
      }
      {
        name: 'violence'
        severityThreshold: 'Medium'
        blocking: false
        enabled: true
        source: 'Completion'
      }
      {
        name: 'jailbreak'
        blocking: false
        enabled: true
        source: 'Prompt'
      }
      {
        name: 'protected_material_text'
        blocking: false
        enabled: true
        source: 'Completion'
      }
      {
        name: 'protected_material_code'
        blocking: false
        enabled: true
        source: 'Completion'
      }
    ]
  }
}
