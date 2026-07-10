# Exemplos Prontos - Copiar/Colar

Copy-paste ready para criar novas migrations.

---

## 1️⃣ Índices Simples (1 Campo)

**Arquivo:** `v1__create_chat_id_index.json`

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
    }
  ]
}
```

---

## 2️⃣ Índices Compostos (Múltiplos Campos)

**Arquivo:** `v2__create_usuario_data_index.json`

```json
{
  "tipo": "indices",
  "database": "tcu_prod",
  "colecao": "chats",
  "indices": [
    {
      "nome": "idx_usuario_data_desc",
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
    }
  ]
}
```

**Campos:**
- `ordem: 1` = Ascendente (A-Z)
- `ordem: -1` = Descendente (Z-A)

---

## 3️⃣ Índice de Texto (Full-Text Search)

**Arquivo:** `v3__create_text_search_index.json`

```json
{
  "tipo": "indices",
  "database": "tcu_prod",
  "colecao": "documentos",
  "indices": [
    {
      "nome": "idx_texto_busca",
      "campos": [
        {
          "nome": "titulo",
          "ordem": "text"
        },
        {
          "nome": "conteudo",
          "ordem": "text"
        }
      ],
      "opcoes": {
        "default_language": "portuguese",
        "weights": {
          "titulo": 10,
          "conteudo": 1
        }
      }
    }
  ]
}
```

---

## 4️⃣ Múltiplos Índices em Uma Migration

**Arquivo:** `v4__create_all_chat_indexes.json`

```json
{
  "tipo": "indices",
  "database": "tcu_prod",
  "colecao": "chats",
  "indices": [
    {
      "nome": "idx_chat_id_unique",
      "campos": [{"nome": "chat_id", "ordem": 1}],
      "opcoes": {"unique": true}
    },
    {
      "nome": "idx_usuario_id",
      "campos": [{"nome": "usuario_id", "ordem": 1}],
      "opcoes": {}
    },
    {
      "nome": "idx_data_criacao",
      "campos": [{"nome": "data_criacao", "ordem": -1}],
      "opcoes": {}
    },
    {
      "nome": "idx_status",
      "campos": [{"nome": "status", "ordem": 1}],
      "opcoes": {}
    }
  ]
}
```

---

## 5️⃣ Inserir Dados Simples (Embutido)

**Arquivo:** `v5__seed_modelos_llm.json`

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
    },
    {
      "model_key": "gemini-2.5-flash",
      "model_type": "LLM",
      "display_name": "Gemini 2.5 Flash",
      "deployment_name": "google-gemini",
      "fornecedora": "VERTEXAI",
      "max_tokens": 100000,
      "custo_por_1k_input": 0.075,
      "custo_por_1k_output": 0.30,
      "ativo": true
    }
  ]
}
```

---

## 6️⃣ Inserir Dados de Arquivo Externo

**Arquivo:** `v6__seed_configuracoes.json`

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

**Arquivo:** `src/migracoes/scripts/modelos_do_env.json`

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
  },
  "ENABLE_CACHE": {
    "chave": "ENABLE_CACHE",
    "valor": true,
    "tipo": "boolean",
    "descricao": "Ativar cache de respostas"
  }
}
```

---

## 7️⃣ Dados com Nested Objects

**Arquivo:** `v7__seed_usuarios_com_prefs.json`

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "usuarios",
  "opcoes": {
    "ordered": false
  },
  "documentos": [
    {
      "usuario_id": "usr_001",
      "nome": "João Silva",
      "email": "joao@tcu.gov.br",
      "ativo": true,
      "preferencias": {
        "tema": "dark",
        "idioma": "pt-BR",
        "notificacoes": {
          "email": true,
          "sms": false,
          "push": true
        }
      },
      "roles": ["analista", "revisor"],
      "data_criacao": "2025-05-08T10:30:00Z"
    },
    {
      "usuario_id": "usr_002",
      "nome": "Maria Santos",
      "email": "maria@tcu.gov.br",
      "ativo": true,
      "preferencias": {
        "tema": "light",
        "idioma": "pt-BR",
        "notificacoes": {
          "email": true,
          "sms": true,
          "push": false
        }
      },
      "roles": ["admin"],
      "data_criacao": "2025-05-08T10:31:00Z"
    }
  ]
}
```

---

## 8️⃣ Inserir com Validação de Duplicatas (ordered=false)

**Arquivo:** `v8__seed_lookup_table.json`

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "status_chat",
  "opcoes": {
    "ordered": false
  },
  "documentos": [
    {
      "code": "ABERTO",
      "descricao": "Chat aberto e aguardando resposta",
      "cor": "#28a745"
    },
    {
      "code": "PENDENTE",
      "descricao": "Aguardando análise",
      "cor": "#ffc107"
    },
    {
      "code": "RESOLVIDO",
      "descricao": "Problema resolvido",
      "cor": "#007bff"
    },
    {
      "code": "FECHADO",
      "descricao": "Chat encerrado",
      "cor": "#6c757d"
    }
  ]
}
```

Ponto-chave: Se algum documento falhar, os outros ainda serão inseridos.

---

## 9️⃣ Combinado: Índices + Dados (2 migrations)

**Arquivo:** `v9__create_feedback_indexes.json`

```json
{
  "tipo": "indices",
  "database": "tcu_prod",
  "colecao": "feedback",
  "indices": [
    {
      "nome": "idx_feedback_id_unique",
      "campos": [{"nome": "feedback_id", "ordem": 1}],
      "opcoes": {"unique": true}
    },
    {
      "nome": "idx_modelo_usuario",
      "campos": [
        {"nome": "model_key", "ordem": 1},
        {"nome": "usuario_id", "ordem": 1}
      ],
      "opcoes": {}
    }
  ]
}
```

**Arquivo:** `v10__seed_feedback_templates.json`

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "feedback",
  "opcoes": {
    "ordered": false
  },
  "documentos": [
    {
      "feedback_id": "tpl_001",
      "type": "template",
      "titulo": "Resposta Útil",
      "emoji": "👍",
      "ativo": true
    },
    {
      "feedback_id": "tpl_002",
      "type": "template",
      "titulo": "Resposta Confusa",
      "emoji": "😕",
      "ativo": true
    }
  ]
}
```

---

## 🔟 Inserir com Dates (ISODate)

**Arquivo:** `v11__seed_eventos.json`

```json
{
  "tipo": "dados",
  "database": "tcu_prod",
  "colecao": "eventos",
  "opcoes": {
    "ordered": false
  },
  "documentos": [
    {
      "evento_id": "evt_001",
      "titulo": "Migração v1 executada",
      "descricao": "Setup inicial do banco",
      "data_evento": "2025-05-08T10:30:00Z",
      "nivel": "info",
      "modulo": "migrations"
    },
    {
      "evento_id": "evt_002",
      "titulo": "Modelos LLM sincronizados",
      "descricao": "6 modelos carregados do banco",
      "data_evento": "2025-05-08T10:32:15Z",
      "nivel": "info",
      "modulo": "startup"
    }
  ]
}
```

---

## Checklist para Criar Nova Migration

```
☐ Número sequencial (v1, v2, v3)
☐ Nome descritivo após __
☐ Arquivo salvo em src/migracoes/scripts/
☐ JSON válido (validar em jsonlint.com)
☐ Database existe ou será criada
☐ Coleção existe ou será criada
☐ Campos obrigatórios presentes:
  ☐ tipo ("indices" ou "dados")
  ☐ database
  ☐ colecao
☐ Se ÍNDICES:
  ☐ array indices com nome, campos, opcoes
☐ Se DADOS:
  ☐ array documentos (ou string com nome arquivo)
  ☐ opcoes.ordered definido (true/false)
☐ Testar: criar v_teste.json, executar migrations, verificar migration_logs
```

---

## Validar JSON

Copie o conteúdo JSON e paste em:
- https://jsonlint.com/
- VS Code com extensão JSON
- `python -m json.tool` em CLI

```bash
cd src/migracoes/scripts
python -m json.tool v1__create_indices.json
```

---

## Executar Migrations Manualmente (Testing)

```python
# Em um script Python ou IPython
import asyncio
from src.infrastructure.mongo.mongo import Mongo
from src.migracoes.cosmodb_motor_migracao import executar_migrations

# Conectar ao MongoDB
await Mongo.conectar()

# Executar
resultado = await executar_migrations()
print(resultado)

# Ver logs
logs = await Mongo.client.migrations_log.migration_logs.find().to_list(None)
for log in logs:
    print(log)
```
