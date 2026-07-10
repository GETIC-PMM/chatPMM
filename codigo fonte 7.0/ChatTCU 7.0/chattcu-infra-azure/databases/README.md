# IaC for Databases -> AI Search and Cosmos DB

## Como usar

1 - Escolha primeiramente qual ambiente vai usar, dev ou prod.

2 - Faça login na subscription respectiva ao ambiente

```console
foo@bar:~/chattcu-infra-azure$ az login
foo@bar:~/chattcu-infra-azure$ cd databases
```

3 - Execute um comando what-if referenciando o arquivo de parametros respectivo ao ambiente

```console
# Para ambiente de dev
foo@bar:~/chattcu-infra-azure/databases$ az deployment sub what-if -l eastus -p databases-dev.bicepparam
# Para ambiente de prod
foo@bar:~/chattcu-infra-azure/databases$ az deployment sub what-if -l eastus -p databases-prod.bicepparam
```

4 - Execute o comando para fazer deploy

```console
# Para ambiente de dev
foo@bar:~/chattcu-infra-azure/databases$ az deployment sub create -l eastus -p databases-dev.bicepparam
# Para ambiente de prod
foo@bar:~/chattcu-infra-azure/databases$ az deployment sub create -l eastus -p databases-prod.bicepparam
```

