
# 📘 Endpoint Genérico de Comandos para Componentes de Agentes em Tela (Pattern Commnad)

Este documento descreve a arquitetura e funcionamento de um endpoint genérico para persistência, resgate e execução de comandos associados a **componentes configuráveis** de agentes, usando o **padrão Command**. A abordagem é extensível para qualquer entidade representada como `ComponentConfig`.

Utilize para **tudo que tange a configuração de compontes de Agentes em tela**. Evitando assim criação de N enpoints, e possibilitando a criação de componentes configuráveis genéricos, com gestão dos respectivos estados.

---

## 📐 Visão Geral da Arquitetura

O sistema é baseado em um endpoint HTTP genérico (`/command/`) que interpreta dinamicamente comandos enviados via DTO e delega sua execução para implementações específicas da interface `Command`.

### Fluxo Geral


![Diagrama de sequência 1](./assets/diagrama-fluxo.png)

1. **Cliente envia um comando via POST** para `/command/`, informando qual operação deseja realizar (ex: `part_process_upsert_command`).
2. O DTO contém os dados do componente (`ComponentConfig`) e seu conteúdo (`content_data`).
3. O servidor resolve a implementação concreta do comando e executa a lógica.
4. O retorno é construído dinamicamente com base na resposta do comando executado.

**Obs.: É de resposabilidade do comando implementado, que extende a classe *Command*, validar a Entrada e fornecer o retorno adequados.**

---

## 📦 Estrutura de Dados

### `ComponentConfigRequestDTO`


DTO da requisição, contendo:


```json
{
  "command": "part_process_upsert_command",
  "content_object": {
    "chat_id": "abc",
    "agent_id": "cbd",
    "component_name": "partProcessComp",
    "content_data": [
      {
        "codigo": 1,
        "numero_ordem_peca": 109,
        "tipo_documento": "Tipo A",
        "tipo_documento_equivalente": "INSTRUÇÃO",
        "assunto": "Teste 001",
        "data_hora_juntada": "2014-03-01T17:24:00"
      }
    ]
  }
}
```

Essa informação é salva no Azure Cosmos na collection: ****

---

## 🧠 Padrão de Projeto: Command

### Interface `Command`

```python
class Command(ABC):
    @abstractmethod
    async def execute(self, *args, **kwargs):
```

Todas as classes que implementam comandos (como insert, fetch, etc..) implementam essa interface.

---

## 🛠️ Implementações de um Comando

### `PartProcessUpsertCommand`

Responsável por inserir ou atualizar dados de peças de processo.

- **Método:** `insert(command: CommandDTO): ComponentConfig`
- **Retorno:** O objeto `ComponentConfig` atualizado ou criado.

### `PartProcessFetchSelectedCommand`

Responsável por buscar configurações específicas de componentes.

- **Método:** `findByChatId(...)`
- **Retorno:** Lista de `ComponentConfig` associada ao `chat_id`, `agent_id` e `componente_name` informado, que unidos formam uma chave composta.

### Outros Comandos

- Extensível a outras implementações (`N_Command`) conforme novos requisitos.

---

## 🧱 Entidades Envolvidas

### `ComponentConfig`

Entidade base que armazena as configurações dos componentes dos agentes.

| Campo            | Tipo        | Descrição |
|------------------|-------------|-----------|
| chat_id          | `str`       | ID do chat vinculado |
| agent_id         | `str`       | ID do agente dono da configuração |
| component_name   | `str`       | Nome do componente configurado |
| content_data     | `list(dict)`| Lista de objetos dinâmicos (ex: peças de processo), dados a serem validados que serão objeto de manipulação em tela
| autor            | `str`       | Identificador do autor |
| cache            | `list(dict)`| Pode ser utilizado de forma diversa |

Obs.: **chat_id, agent_id e compoent_name** forma uma **chave composta**.

### `PartProcess`
É uma implementação existente que pode ser usada como exemplo, feita para o o Agente de Voto com a Geração da Minuta.
Exemplo de estrutura de item em `content_data`.

| Campo                      | Tipo    |
|----------------------------|---------|
| chat_id                    | `str`   |
| codigo                     | `int`   |
| assunto                    | `str`   |
| tipo_documento             | `str`   |
| tipo_documento_equivalente| `str`   |
| data_hora_juntada         | `datetime` |
| numero_ordem_peca         | `int`   |

### Diagrama de entidade

Desconsiderar: Agent, que seria uma prospecção futura, no intento de uma generalização onde os componentes poderiam vir dos agentes.

![Diagrama de Classes](./assets/diagrama-entidade.png)

## 📡 Endpoint HTTP

### `POST /command/`

Esse endpoint recebe o `ComponentConfigRequestDTO` contendo:

- O nome do comando a ser executado (`command`)
- O objeto de conteúdo do componente (`content_object`)

---

#### Exemplo de Uso:

```http
POST /command/
Content-Type: application/json

{
  "command": "part_process_upsert_command",
  "content_object": {
    "chat_id": "...",
    "agent_id": "...",
    "component_name": "...",
    "content_data": [...]
  }
}
```

---

## 🔐 Considerações Técnicas

- A resolução da implementação concreta de `Command` é feita dinamicamente.
- Existe uma **restrição de injeção por módulo**, garantindo que apenas comandos válidos do escopo estejam acessíveis.
- Os dados são persistidos no **CosmosDB**, através do repositório de `ComponentConfig`.

---

## 🧩 Extensibilidade

Esse modelo permite fácil expansão para outros tipos de conteúdo e comandos:
- Novos comandos → basta implementar `Command`
