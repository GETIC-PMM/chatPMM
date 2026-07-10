# IaC for Functions

## Como usar

1 - Escolha primeiramente qual ambiente vai usar, dev ou prod.

2 - Faça login na subscription respectiva ao ambiente

```console
foo@bar:~/chattcu-infra-azure$ az login
foo@bar:~/chattcu-infra-azure$ cd functions
```

3 - Execute um comando what-if referenciando o arquivo de parametros respectivo ao ambiente

```console
# Para ambiente de dev
foo@bar:~/chattcu-infra-azure/functions$ az deployment sub what-if -l eastus -p functions-dev.bicepparam
# Para ambiente de prod
foo@bar:~/chattcu-infra-azure/functions$ az deployment sub what-if -l eastus -p functions-prod.bicepparam
```

4 - Execute o comando para fazer deploy

```console
# Para ambiente de dev
foo@bar:~/chattcu-infra-azure/functions$ az deployment sub create -l eastus -p functions-dev.bicepparam
# Para ambiente de prod
foo@bar:~/chattcu-infra-azure/functions$ az deployment sub create -l eastus -p functions-prod.bicepparam
```
