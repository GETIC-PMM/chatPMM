# Motor de Migrações CosmosDB - Guia Completo

## Visão Geral

Sistema **tipo Flyway** para executar migrações no MongoDB/CosmosDB de forma controlada e sincronizada. Funciona como:

- ✅ Versioning automático de migrations
- ✅ Lock distribuído (múltiplos pods)
- ✅ Registro de execução (audit trail)
- ✅ Idempotente (pula migrations já executadas)

---

## Arquitetura

### Componentes Principais

```
CosmoDBMotorMigracoes
├── inicializar(mongo_client)
│   └── Setup collections + índices TTL
├── executar_todas_as_migrations()
│   ├── _adquirir_lock()        # Lock distribuído
│   ├── _descobrir_migrations()  # Scan v*.json
│   ├── _executar_migration()    # Rota por tipo
│   ├── _registrar_log_migracao()
│   └── _liberar_lock()
├── _executar_migracao_indices()  # CREATE INDEX
└── _executar_migracao_dados()    # INSERT DOCUMENTS
```

### Collections Criadas Automaticamente

| Collection | Propósito | TTL |
|-----------|-----------|-----|
| `migration_logs` | Registro de todas as execuções | Nenhum |
| `migration_locks` | Lock distribuído entre pods | 5 min (300s) |

---

## Tipos de Migrações

### 1. Migração de Índices (`tipo: "indices"`)

**Propósito:** Criar/atualizar índices em uma coleção.

**Quando usar:**
- Setup inicial de índices
- Otimização de queries
- Índices únicos para validação

**Arquivo:** `v<numero>__<descricao>.json`

**Exemplo:** `v1__create_indices.json`

```json
{
  "tipo": "indices",
  "database": "tcu_prod",
  "colecao": "chats",
  "indices": [
    {
      "nome": "idx_chat_id_unique",
      "campos": [
        {
          "nome": "chat_id",
          "ordem": 1
        }
      ],
      "opcoes": {
        "unique": true
      }
    },
    {
      "nome": "idx_usuario_data",
      "campos": [
        {
          "nome": "usuario_id",
          "ordem": 1
        },
        {
          "nome": "data_criacao",
          "ordem": -1
        }
      ],
      "opcoes": {
        "background": true
      }
    },
    {
      "nome": "idx_texto_busca",
      "campos": [
        {
          "nome": "conteudo",
          "ordem": "text"
        }
      ],
      "opcoes": {
        "default_language": "portuguese"
      }
    }
  ]
}
```

**Comportamento:**
- Coleção criada vazia se não existir
- Índices aplicados sequencialmente
- Índices já existentes são ignorados (idempotente)
- CosmosDB: erros "unique index cannot be modified" são absorvidos

**Log retornado:**
```
{
  "mensagem": "3 índices criados",
  "indices_criados": 3
}
```

---

### 2. Migração de Dados (`tipo: "dados"`)

**Propósito:** Inserir dados iniciais/sementes em uma coleção.

**Quando usar:**
- Dados de configuração globais
- Modelos padrão do sistema
- Lookup tables / enum documents

**Arquivo:** `v<numero>__<descricao>.json`

**Exemplo 1:** `v2__seed_modelos_llm.json` (dados embutidos)

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "modelos_llm",
  "opcoes": {
    "ordered": false
  },
  "documentos": [
    {
      "model_key": "gpt-5.5-thinking",
      "model_type": "LLM",
      "display_name": "GPT-5.5 Thinking",
      "deployment_name": "gpt-55-thinking",
      "fornecedora": "AZURE",
      "max_tokens": 32000,
      "custo_por_1k_input": 0.80,
      "custo_por_1k_output": 3.20,
      "ativo": true
    },
    {
      "model_key": "claude-opus-4.7",
      "model_type": "LLM",
      "display_name": "Claude Opus 4.7",
      "deployment_name": "anthropic-opus",
      "fornecedora": "AWS",
      "max_tokens": 200000,
      "custo_por_1k_input": 15.00,
      "custo_por_1k_output": 75.00,
      "ativo": true
    }
  ]
}
```

**Exemplo 2:** `v3__seed_configuracoes.json` (dados em arquivo externo)

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "configuracoes",
  "opcoes": {
    "ordered": true
  },
  "documentos": "modelos_do_env.json"
}
```

Arquivo `scripts/modelos_do_env.json`:
```json
{
  "TIMEOUT_LLM": {
    "chave": "TIMEOUT_LLM",
    "valor": 300,
    "tipo": "integer",
    "descricao": "Timeout padrão para chamadas LLM (segundos)"
  },
  "MAX_RETRIES": {
    "chave": "MAX_RETRIES",
    "valor": 3,
    "tipo": "integer",
    "descricao": "Tentativas máximas de requisição"
  }
}
```

**Behavior `opcoes.ordered`:**

| ordered | Comportamento |
|---------|--------------|
| `true` | Insere sequencialmente, para na primeira falha. Se 10 documentos: falha no #3 → apenas #1, #2 inseridos |
| `false` | Insere independentemente. Se falhar: log warning + retorna contagem parcial. **Recomendado** |

**Log retornado:**
```
{
  "mensagem": "15 modelos inseridos",
  "documentos_inseridos": 15
}
```

Ou (com `ordered=false` e falhas parciais):
```
{
  "mensagem": "Inserção parcial - 14 documentos no total",
  "documentos_totais": 14
}
```

---

## Convenção de Nomes

Padrão Flyway: `v<numero>__<descricao>.json`

Exemplos válidos:
```
v1__create_indices.json
v2__seed_modelos_llm.json
v3__create_chat_indexes.json
v10__add_feedback_table.json
v100__migrate_to_new_schema.json
```

**Regras:**
- Sempre comece com `v` (minúsculo)
- Número sequencial (1, 2, 3, ...)
- Dois underscores `__`
- Descrição em snake_case
- Extensão `.json`

---

## Lock Distribuído

### Problema Resolvido

Em K8s com múltiplos pods:
```
Pod A: iniciando migrations  ⏳
Pod B: iniciando migrations  ⏳  ← Conflito! Ambos executam ao mesmo tempo
Pod C: iniciando migrations  ⏳
```

### Solução: Lock no MongoDB

```
Pod A adquire lock → executa migrations → libera lock
Pod B aguarda... (lock expirado) → executa migrations
Pod C aguarda...
```

### Implementação

**Timeout:** 300 segundos (5 min)

Se Pod A travar:
```
Tempo: 0s   → Pod A adquire lock (expira em 300s)
Tempo: 250s → Pod A trava (sem liberar lock)
Tempo: 300s → Pod B detecta lock expirado → substitui → executa
```

**Documento lock no MongoDB:**
```json
{
  "_id": "migracoes",
  "lock_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
  "criado_em": ISODate("2025-05-08T10:30:00Z"),
  "expires_at": ISODate("2025-05-08T10:35:00Z"),
  "pod_id": "src.migracoes.cosmodb_motor_migracao"
}
```

TTL index automático limpa locks expirados:
```
Index: { expires_at: 1 }, expireAfterSeconds: 0
```

---

## Fluxo de Execução

```
1. aplicação startup
   ↓
2. executar_migrations()
   ├─ conectar ao MongoDB (se não conectado)
   ├─ CosmoDBMotorMigracoes()
   └─ engine.inicializar(Mongo)
      ├─ setup migration_logs collection
      ├─ setup migration_locks com TTL index
      └─ cria índice em migration_logs
   ↓
3. engine.executar_todas_as_migrations()
   ├─ _adquirir_lock()
   │  └─ insere documento lock com expiry
   ├─ _descobrir_migrations()
   │  └─ escaneia /scripts/v*.json em ordem
   ├─ Para cada migration:
   │  ├─ _verificar_se_executada(script_index)
   │  │  └─ busca em migration_logs
   │  ├─ Se já executada → pula (idempotente)
   │  ├─ Senão:
   │  │  ├─ parse JSON
   │  │  ├─ _executar_migration()
   │  │  │  ├─ tipo INDICES? → _executar_migracao_indices()
   │  │  │  └─ tipo DADOS? → _executar_migracao_dados()
   │  │  └─ _registrar_log_migracao()
   │  └─ tratamento de erros por migration
   ├─ _liberar_lock()
   └─ retorna resultado
   ↓
4. Resultado
   {
     "executadas": ["v1", "v2"],
     "falhadas": [],
     "puladas": [],
     "tempo_total_ms": 1234
   }
```

---

## Registro de Execução (Audit Trail)

Cada migration executada gera log em `migration_logs`:

**Sucesso:**
```json
{
  "_id": ObjectId("..."),
  "script_index": "v1",
  "nome_arquivo": "v1__create_indices.json",
  "data_hora": ISODate("2025-05-08T10:30:15.234Z"),
  "sucesso": true,
  "mensagem": "3 índices criados",
  "tempo_execucao_ms": 245.5
}
```

**Falha:**
```json
{
  "_id": ObjectId("..."),
  "script_index": "v2",
  "nome_arquivo": "v2__seed_dados.json",
  "data_hora": ISODate("2025-05-08T10:30:20.100Z"),
  "sucesso": false,
  "mensagem": "Erro: Campo 'database' não encontrado na migration de índices",
  "tempo_execucao_ms": null
}
```

**Consultar histórico:**
```python
# MongoDB shell
db.migration_logs.find().sort({ data_hora: -1 }).limit(20)

# Python motor
async with Mongo.client.begin_session() as session:
    logs = await session.client.migrations.migration_logs.find().to_list(None)
```

---

## Tratamento de Erros

### Por Nível

#### 1. Erro ao adquirir lock
```
Retorno: { erro: "Não conseguiu adquirir lock de migracoes" }
Ação: Abortа. Próximo startup tenta novamente.
```

#### 2. Erro ao carregar arquivo JSON
```
Erro: FileNotFoundError | json.JSONDecodeError
Log: ERROR - Erro ao executar migration v2
Resultado: falhadas.append("v2"), continua para v3
```

#### 3. Erro ao criar índice
```
CosmosDB: "unique index cannot be modified" → ignorado (idempotente)
CosmosDB: "already exists" → ignorado (idempotente)
Outro: → log warning, migration marcada como falhada
```

#### 4. Erro ao inserir dados
```
ordered=true: para na primeira falha (sucesso parcial)
ordered=false: continua, retorna contagem final
```

#### 5. Erro ao liberar lock
```
Logged como erro, mas não falha o processo
Próximo startup detecta expiração e retoma
```

---

## Casos de Uso Práticos

### Caso 1: Novo Projeto (Setup Inicial)

```
v1__create_indices.json
├─ database: tcu_prod
├─ colecao: chats
└─ indices: chat_id (unique), usuario_id, data_criacao

v2__seed_modelos_llm.json
├─ database: tcu_prod
├─ colecao: modelos_llm
└─ documentos: [GPT-5.5, Claude-4.7, etc]

v3__seed_configuracoes.json
├─ database: tcu_prod
├─ colecao: configuracoes
└─ documentos: modelos_do_env.json (arquivo externo)
```

### Caso 2: Adicionar Novo Campo

```
v4__add_feedback_indexes.json
├─ database: tcu_prod
├─ colecao: feedback
└─ indices:
   ├─ model_key (unique)
   ├─ usuario_id
   └─ sentimento (para filtros)
```

### Caso 3: Recuperação de Dados

Se migration v2 falhou parcialmente:

```
v5__reinsert_missing_models.json
├─ documentos: [modelos que falharam]
└─ opcoes: { ordered: false }
```

MongoDB não insere duplicatas (índice unique).

---

## Configuração e Deploy

### Startup Automático

Em `src/main.py` (FastAPI startup):

```python
from src.migracoes.cosmodb_motor_migracao import executar_migrations

@app.on_event("startup")
async def startup():
    # ... outras configurações ...
    resultado = await executar_migrations()
    logger.info(f"Migrations: {resultado}")
```

### Variáveis de Ambiente

```bash
# .env
DB_NAME_MIGRATIONS=migrations_log
COLLECTION_NAME_MIGRATIONS_LOG=migration_logs
# LOCK_TIMEOUT_SECONDS=300 (hardcoded)
```

### K8s Deployment

Múltiplos replicas funcionam normalmente:

```yaml
replicas: 3  # 3 pods
# Pod A executa migrations
# Pod B aguarda lock
# Pod C aguarda lock
# Após Pod A liberar: Pod B executa
```

---

## Exemplos Completos

### Exemplo Completo 1: Blog

```json
{
  "tipo": "indices",
  "database": "blog_db",
  "colecao": "posts",
  "indices": [
    {
      "nome": "idx_slug_unique",
      "campos": [{"nome": "slug", "ordem": 1}],
      "opcoes": {"unique": true}
    },
    {
      "nome": "idx_autor_data",
      "campos": [
        {"nome": "autor_id", "ordem": 1},
        {"nome": "data_publicacao", "ordem": -1}
      ],
      "opcoes": {}
    },
    {
      "nome": "idx_tags_search",
      "campos": [{"nome": "tags", "ordem": 1}],
      "opcoes": {}
    }
  ]
}
```

### Exemplo Completo 2: Dados Iniciais

```json
{
  "tipo": "dados",
  "database": "blog_db",
  "colecao": "autores",
  "opcoes": {"ordered": false},
  "documentos": [
    {
      "id": "author_1",
      "nome": "João Silva",
      "email": "joao@example.com",
      "bio": "Engenheiro de Software",
      "ativo": true
    },
    {
      "id": "author_2",
      "nome": "Maria Santos",
      "email": "maria@example.com",
      "bio": "Arquiteta de Sistemas",
      "ativo": true
    }
  ]
}
```

---

## Troubleshooting

| Problema | Causa | Solução |
|----------|-------|---------|
| "Não conseguiu adquirir lock" | Outro pod executando | Aguarde liberação (5 min max) |
| "Campo 'database' não encontrado" | JSON inválido | Validar sintaxe JSON |
| "Índice já existe" | Migration rodou 2x | Normal (idempotente), ignore |
| "Documento duplicado" (unique violation) | `ordered=true` + dados duplicados | Usar `ordered=false` ou remover duplicatas |
| "Arquivo não encontrado" | Caminho relativo errado | Verificar path em `MIGRATIONS_DIR` |
| Lock não libera | Pod travou | Aguardar TTL (300s) ou reiniciar |

---

## Performance

### Benchmarks Esperados

| Operação | Tempo |
|----------|-------|
| Adquirir lock | ~50ms |
| Descobrir 10 migrations | ~10ms |
| Criar índice simples | ~100-500ms |
| Inserir 100 documentos | ~200-800ms (depende tamanho) |
| Liberar lock | ~30ms |

**Total esperado para v1..v10:** 2-5 segundos

### Otimizações

- Criar índices **antes** de inserir dados em larga escala
- Usar `ordered=false` para dados com risco de duplicatas
- Separar migrations grandes em várias menores

---

## API Pública

### Função Principal

```python
async def executar_migrations() -> Dict[str, Any]:
    """
    Executa todas as migrations pendentes.

    Retorna:
    {
        "executadas": ["v1", "v2", "v3"],
        "falhadas": [],
        "puladas": [],
        "tempo_total_ms": 1234.5,
        "total": 3
    }

    Ou em caso de erro:
    {
        "executadas": [],
        "falhadas": [],
        "tempo_total_ms": 0,
        "erro": "Não conseguiu adquirir lock de migracoes"
    }
    """
```

---

## Referências

- **Flyway:** https://flywaydb.org/documentation/concepts/migrations
- **MongoDB TTL:** https://docs.mongodb.com/manual/core/index-ttl/
- **Motor Async:** https://motor.readthedocs.io/
