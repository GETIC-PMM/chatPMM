using 'openai.bicep'
param dev = false
var abbrs = loadJsonContent('../abbreviations.json')
param location = 'East US'
param contactemail = 'selmison.miranda@tcu.gov.br'
var baseName = 'chattcu'
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'
var subnetName2 = 'snet-openai-tcu-eastus'
param subnetRef2 = '${vnetName}/${subnetName2}'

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

param azureOpenAIInfo = {
  location: location
  name: [
    {
      name: 'openai-tcu-eastus-002'
      subscriptionId: '824673c6-1bdd-4103-9f5b-dc6889d23172'
      subnetRef: 'vnet-IA-prod-eastus-001/snet-openai-tcu-eastus'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
    {
      name: 'openai-tcu-eastus-003'
      subscriptionId: '63853326-88af-4fb8-8437-25464d74312b'
      subnetRef: 'vnet-IA-prod-eastus-003/snet-openai-tcu-eastus-003'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
    {
      name: 'openai-tcu-eastus-004'
      subscriptionId: '689dea11-c83a-4590-af90-0e88b5863b09'
      subnetRef: 'vnet-IA-prod-eastus-004/snet-openai-tcu-eastus-004'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
    {
      name: 'openai-tcu-eastus-005'
      subscriptionId: '22e9f870-d0e3-4c6c-8ff8-812eff685a98'
      subnetRef: 'vnet-IA-prod-eastus-005/snet-openai-tcu-eastus-005'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
  ]
  sku: 'S0'
  publicNetwork: 'Disabled'
  subnetRef: subnetRef
  Deployments: [
    {
      name: 'Dalle3'
      skuName: 'Standard'
      skuCapacity: 1
      modelFormat: 'OpenAI'
      modelVersion: '3.0'
      modelName: 'dall-e-3'
      currentCapacity: 1
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'GPT-4o'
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
      name: 'gpt-4o-mini'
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
      skuCapacity: 80
      modelFormat: 'OpenAI'
      modelVersion: '0125-Preview'
      modelName: 'gpt-4'
      currentCapacity: 80
      raiPolicyName: 'annotated_only'
      versionUpgradeOption: 'OnceCurrentVersionExpired'
    }
    {
      name: 'o1-mini'
      skuName: 'GlobalStandard'
      skuCapacity: 5000
      modelFormat: 'OpenAI'
      modelVersion: '2024-09-12'
      modelName: 'o1-mini'
      currentCapacity: 5000
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
      raiPolicyName: 'Microsoft.DefaultV2'
    }
    {
      name: 'o1-preview'
      skuName: 'GlobalStandard'
      skuCapacity: 5000
      modelFormat: 'OpenAI'
      modelVersion: '2024-09-12'
      modelName: 'o1-preview'
      currentCapacity: 5000
      versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
      raiPolicyName: 'Microsoft.DefaultV2'
    }
    {
      name: 'Text-Embedding-3-Large'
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
      name: 'Text-Embedding-3-Small'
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
      name: 'openai-tcu-eastus2-002'
      subscriptionId: '824673c6-1bdd-4103-9f5b-dc6889d23172'
      subnetRef: 'vnet-IA-prod-eastus-001/snet-openai-tcu-eastus'
      rg: 'rg-openai-tcu-eastus-002'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
    {
      name: 'openai-tcu-eastus2-003'
      subscriptionId: '63853326-88af-4fb8-8437-25464d74312b'
      subnetRef: 'vnet-IA-prod-eastus-003/snet-openai-tcu-eastus-003'
      rg: 'rg-openai-tcu-eastus-003'
      rgPrvtEndpoint: 'rg-IA-prod-vnet-eastus'
    }
    {
      name: 'openai-tcu-eastus2-004'
      subscriptionId: '689dea11-c83a-4590-af90-0e88b5863b09'
      subnetRef: 'vnet-IA-prod-eastus-004/snet-openai-tcu-eastus-004'
      rg: 'rg-openai-tcu-eastus-004'
      rgPrvtEndpoint: 'rg-openai-tcu-eastus-004'
    }
    {
      name: 'openai-tcu-eastus2-005'
      subscriptionId: '22e9f870-d0e3-4c6c-8ff8-812eff685a98'
      subnetRef: 'vnet-IA-prod-eastus-005/snet-openai-tcu-eastus-005'
      rg: 'rg-openai-tcu-eastus-005'
      rgPrvtEndpoint: 'rg-openai-tcu-eastus-005'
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
      name: 'o1-preview'
      skuName: 'Standard'
      skuCapacity: 100
      modelFormat: 'OpenAI'
      modelVersion: '2024-09-12'
      modelName: 'o1-preview'
      currentCapacity: 100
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
