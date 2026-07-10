<VSCode.Cell language="markdown">
# Mapeamento de Funções do Notebook para Módulos Python

Abaixo está o detalhamento de onde cada função do notebook deve ser alocada na estrutura modular do projeto:

## 1. Módulo: `core/cria_index_normas.py`
- **cria_index_normas**
- **cria_index_normas_vetorial**

Essas funções são responsáveis pela criação dos índices no Azure Cognitive Search, tanto o tradicional quanto o vetorial.

---

## 2. Módulo: `core/data_processing.py`
- **split_text**
- **remover_tags_html**
- **prepara_trechos**
- **prepara_dados**

Funções de processamento de dados, limpeza de texto, divisão em trechos e preparação dos dados para indexação.

---

## 3. Módulo: `core/index.py`
- **popula_indice**
- **popula_indice_vector**

Funções responsáveis por popular (inserir documentos) nos índices criados.

---

## 4. Módulo: `core/vectorization.py`
- **create_sections_vector**

Função responsável por gerar embeddings/vetores para os trechos e preparar para indexação vetorial.

---

## 5. Módulo: `core/azure_clients.py`
- **Inicialização de credenciais e clientes Azure**
  - Exemplo: criação de `search_credential`, `token_provider`, `index_client`
  - Funções utilitárias para autenticação e obtenção de clientes

---

## 6. Módulo: `scripts/normas_indice_completo.py` (ou `automacao_normas_indice_completo.py`)
- **Função principal de orquestração**
  - Carrega variáveis fixas e configurações
  - Chama funções dos módulos acima para executar o fluxo completo: download, filtro, criação de índice, processamento, indexação e vetorização
  - Exemplo: `main`, `carrega_variaveis_fixas`, `popula_indice_main`, `indexa_normas_main`, `configura_embeddings`

---

## 7. Outros
- **Importações e variáveis globais**: Devem ser organizadas no início de cada módulo, evitando duplicidade.
- **Funções auxiliares**: Se houver funções utilitárias genéricas, podem ser movidas para `services/utils.py`.

---

## Exemplo de Fluxo no Script Principal

1. Carregar variáveis e configurações (`carrega_variaveis_fixas`, `configura_embeddings`)
2. Baixar e filtrar dados (`popula_indice_main`)
3. Criar/deletar índice (`cria_index_normas`)
4. Processar e indexar dados em lotes (`indexa_normas_main`)
5. Vetorizar dados, se necessário (`create_sections_vector`, `popula_indice_vector`)

---

**Dica:** Sempre que possível, mantenha as funções puras e bem separadas por responsabilidade, facilitando manutenção e testes.



---
```
[Início]
   |
   v
[1. Importação de Bibliotecas]
   |
   v
[2. Inicialização de Variáveis e Clientes Azure]
   |
   v
[3. Definição de Funções]
   |---> [3.1. Funções de Criação de Índice]
   |         - cria_index_normas
   |         - cria_index_normas_vetorial
   |
   |---> [3.2. Funções de Processamento de Dados]
   |         - split_text
   |         - remover_tags_html
   |         - prepara_trechos
   |         - prepara_dados
   |
   |---> [3.3. Funções de Indexação]
   |         - popula_indice
   |         - popula_indice_vector
   |
   |---> [3.4. Funções de Vetorização]
   |         - create_sections_vector
   |
   v
[4. Função Principal (main)]
   |
   |---> [4.1. Carregar dados]
   |---> [4.2. Filtrar dados]
   |---> [4.3. Criar/Deletar índice]
   |---> [4.4. Processar e indexar dados em lotes]
   |---> [4.5. Vetorizar dados (opcional)]
   |
   v
[5. Execução via Script]
   |
   v
[Fim]

```

```
/
├── docker-compose.yaml
├── Dockerfile
├── Dockerfile.dev
├── README.md
├── requirements.txt
├── requirements_test.txt
├── documentacao/
│   ├── exec.md
│   ├── GUIA_CRON_MONITORING.md
├── init/
│   ├── cronjob
│   ├── entrypoint.sh
│   ├── monitor_cron.sh
│   ├── run_with_env_juris.sh
│   └── run_with_env_normas.sh
├── src/
│   ├── app.py
│   ├── config/
│   │   ├── env.py
│   │   └── logging_config.py
│   ├── core/
│   │   ├── indice.py
│   │   ├── vectorization.py
│   │   ├── normas/
│   │   │   ├── data_processing_normas.py
│   │   │   ├── index_normas.py
│   │   │   └── vectorization_normas.py
│   │   └── jurisprudencia/
│   │       ├── data_processing_jurisprudencia.py
│   │       ├── index_jurisprudencia.py
│   │       └── vectorization_jurisprudencia.py
│   ├── scripts/
│   │   ├── normas_indice_completo.py
│   │   └── jurisprudencia_indice_completo.py
│   └── services/
│       ├── cosmos_service.py
│       ├── limpa_cron_log.py
│       ├── trata_dados.py
│       └── utils.py
└── notebooks/
    ├── automacao_normas_indice_completo.ipynb
    └── indice_jurisprudencia.ipynb
```