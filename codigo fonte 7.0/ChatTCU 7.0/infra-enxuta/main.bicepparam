using 'main.bicep'

// Prefixo dos recursos (minúsculas, 3-12 chars). Troque se quiser.
param baseName = 'chattcu'

// Região. gpt-4o e embeddings têm boa cota em eastus / eastus2.
param location = 'eastus'

// Object ID do principal que RODA o backend e vai ler os segredos do Key Vault.
// Para testes locais com `az login`, use o SEU id:
//   az ad signed-in-user show --query id -o tsv
// Deixe '' para conceder a role manualmente depois.
param backendPrincipalId = ''

// Modelos a implantar. Ajuste conforme sua cota (Quotas > Cognitive Services no portal).
param openAiDeployments = [
  {
    name: 'gpt-5-mini'
    modelName: 'gpt-5-mini'
    modelVersion: '2025-08-07'
    skuName: 'GlobalStandard'
    capacity: 30
  }
  {
    name: 'text-embedding-3-large'
    modelName: 'text-embedding-3-large'
    modelVersion: '1'
    skuName: 'Standard'
    capacity: 30
  }
]
