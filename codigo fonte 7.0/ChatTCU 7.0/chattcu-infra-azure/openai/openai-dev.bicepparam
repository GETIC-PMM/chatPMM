using 'openai.bicep'
var abbrs = loadJsonContent('../abbreviations.json')
param dev = true
param location = 'East US'
param contactemail = 'selmison.miranda@tcu.gov.br'
var baseName = 'chattcu-dev'
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'
var subnetName2 = 'snet-openai-tcu-eastus'
param subnetRef2 = '${vnetName}/${subnetName2}'

param vnetInfo = {
  name: 'vnet-IA-dese-eastus-001'
  rg: 'rg-IA-dese-vnet-eastus'
  defaultSubnet: {
    name: '${abbrs.networkVirtualNetworksSubnets}${baseName}'
    addressPrefix: '172.24.84.0/27'
    caeAddressPrefix: '172.24.84.64/26'
    caeRouteTableId: 'rt-default-apim-tcu-ai-integration-dev'
  }
}

param azureOpenAIInfo = {
  location: location
  name: [
    {
      name: 'openai-tcu-dev-eastus-001'
      subscriptionId: 'c43a1fd1-4604-4581-933f-750188c2632b'
      subnetRef: 'vnet-IA-dese-eastus-001/snet-chattcu-dev'
      rgPrvtEndpoint: 'rg-IA-dese-vnet-eastus'
    }
  ]
  sku: 'S0'
  publicNetwork: 'Enabled'
  subnetRef: subnetRef
  Deployments: [
    {
      name: 'gpt-4o'
      skuName: 'Standard'
      skuCapacity: 1000
      modelFormat: 'OpenAI'
      modelVersion: '2024-08-06'
      modelName: 'gpt-4o'
      currentCapacity: 1000
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'GPT-4o-mini'
      skuName: 'Standard'
      skuCapacity: 2000
      modelFormat: 'OpenAI'
      modelVersion: '2024-07-18'
      modelName: 'gpt-4o-mini'
      currentCapacity: 2000
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'GPT-4-Turbo'
      skuName: 'Standard'
      skuCapacity: 30
      modelFormat: 'OpenAI'
      modelVersion: '0125-Preview'
      modelName: 'gpt-4'
      currentCapacity: 30
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'text-embedding-3-large'
      skuName: 'Standard'
      skuCapacity: 350
      modelFormat: 'OpenAI'
      modelVersion: '1'
      modelName: 'text-embedding-3-large'
      currentCapacity: 350
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'text-embedding-3-small'
      skuName: 'Standard'
      skuCapacity: 350
      modelFormat: 'OpenAI'
      modelVersion: '1'
      modelName: 'text-embedding-3-small'
      currentCapacity: 350
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'Text-Embedding-Ada-002'
      skuName: 'Standard'
      skuCapacity: 240
      modelFormat: 'OpenAI'
      modelVersion: '2'
      modelName: 'text-embedding-ada-002'
      currentCapacity: 240
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
  ]
}

param azureOpenAIInfo2 = {
  location: 'eastus2'
  name: [
    {
      name: 'openai-tcu-dev-eastus-002'
      subscriptionId: 'c43a1fd1-4604-4581-933f-750188c2632b'
      subnetRef: 'vnet-IA-dese-eastus-001/snet-chattcu-dev'
      rg: 'rg-chattcu-dev'
      rgPrvtEndpoint: 'rg-IA-dese-vnet-eastus'
    }
  ]
  sku: 'S0'
  publicNetwork: 'Disabled'
  subnetRef: subnetRef
  Deployments: [
    {
      name: 'gpt-4o'
      skuName: 'Standard'
      skuCapacity: 1000
      modelFormat: 'OpenAI'
      modelVersion: '2024-08-06'
      modelName: 'gpt-4o'
      currentCapacity: 1000
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
    {
      name: 'gpt-4o-mini'
      skuName: 'Standard'
      skuCapacity: 2000
      modelFormat: 'OpenAI'
      modelVersion: '2024-07-18'
      modelName: 'gpt-4o-mini'
      currentCapacity: 2000
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
    {
      name: 'gpt-4o-realtime-preview'
      skuName: 'GlobalStandard'
      skuCapacity: 1
      modelFormat: 'OpenAI'
      modelVersion: '2024-10-01'
      modelName: 'gpt-4o-realtime-preview'
      currentCapacity: 1
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
    {
      name: 'o1'
      skuName: 'GlobalStandard'
      skuCapacity: 5000
      modelFormat: 'OpenAI'
      modelVersion: '2024-12-17'
      modelName: 'o1'
      currentCapacity: 5000
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
    {
      name: 'o3-mini'
      skuName: 'GlobalStandard'
      skuCapacity: 5000
      modelFormat: 'OpenAI'
      modelVersion: '2025-01-31'
      modelName: 'o3-mini'
      currentCapacity: 5000
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    }
    {
      name: 'text-embedding-3-large'
      skuName: 'Standard'
      skuCapacity: 350
      modelFormat: 'OpenAI'
      modelVersion: '1'
      modelName: 'text-embedding-3-large'
      currentCapacity: 350
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'NoAutoUpgrade'
    }
    {
      name: 'text-embedding-3-small'
      skuName: 'Standard'
      skuCapacity: 350
      modelFormat: 'OpenAI'
      modelVersion: '1'
      modelName: 'text-embedding-3-small'
      currentCapacity: 350
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'NoAutoUpgrade'
    }
    {
      name: 'text-embedding-ada-002'
      skuName: 'Standard'
      skuCapacity: 350
      modelFormat: 'OpenAI'
      modelVersion: '2'
      modelName: 'text-embedding-ada-002'
      currentCapacity: 350
      raiPolicyName: 'Microsoft.DefaultV2'
      versionUpgradeOption: 'NoAutoUpgrade'
    }
  ]
}

