using 'apim.bicep'
param dev = true
param location = 'East US'
param contactemail = 'selmison.miranda@tcu.gov.br'
param apimRGName = 'rg-apim-tcu-ai-dev'
var OpenAPI = 'https://github.com/Azure/azure-rest-api-specs/blob/main/specification/cognitiveservices/data-plane/AzureOpenAI/inference/stable/2024-10-21/inference.json'
param azureOpenAIName = 'openai-tcu-dev-eastus-001'
var policyFragments = [
  {
    name: 'Inbound-CustomRateLimiter'
    content: loadTextContent('apim-dev/Inbound-CustomRateLimiter.xml')
  }
  {
    name: 'Inbound-Logger'
    content: loadTextContent('apim-dev/Inbound-Logger.xml')
  }
  {
    name: 'Outbound-CustomRateLimiter'
    content: loadTextContent('apim-dev/Outbound-CustomRateLimiter.xml')
  }
  {
    name: 'Outbound-Logger'
    content: loadTextContent('apim-dev/Outbound-Logger.xml')
  }
  {
    name: 'quota-claude'
    content: loadTextContent('apim-dev/quota-claude.xml')
  }
  {
    name: 'quotas-usuarios'
    content: loadTextContent('apim-dev/quotas-usuarios.xml')
  }
  {
    name: 'quota-update-completions-claude'
    content: loadTextContent('apim-dev/quota-update-completions-claude.xml')
  }
  {
    name: 'quota-update-completions-usuarios'
    content: loadTextContent('apim-dev/quota-update-completions-usuarios.xml')
  }
  {
    name: 'quota-update-embeddings-claude'
    content: loadTextContent('apim-dev/quota-update-embeddings-claude.xml')
  }
  {
    name: 'quota-update-embeddings-usuarios'
    content: loadTextContent('apim-dev/quota-update-embeddings-usuarios.xml')
  }
  {
    name: 'validate-token-entra-id'
    content: loadTextContent('apim-dev/validate-token-entra-id.xml')
  }
]

param apimInfo = {
  name: 'apim-tcu-ai-dev'
  location: location
  sku: 'Developer'
  policyFragments: policyFragments
  capacity: 1
  openAIServiceName: 'openai-tcu-dev-eastus-001'
  openAPIDefinition: OpenAPI
  Backends: ['openai-tcu-dev-eastus-001']
  properties:{
    publisherEmail: 'campelom@tcu.gov.br'
    publisherName: 'TCU'
  }
}

