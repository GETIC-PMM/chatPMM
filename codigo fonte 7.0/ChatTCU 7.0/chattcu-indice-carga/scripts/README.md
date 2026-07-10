# Scripts de Merge Automático

Este diretório contém scripts para automatizar merges entre branches protegendo arquivos específicos.

## Arquivos

### Para merge main -> dev (desenvolvimento)
- `merge-main-to-dev.sh` - Script bash para merge main para dev
- `merge_main_to_dev.py` - Script Python para merge main para dev
- `protected_files.conf` - Arquivos protegidos no merge para dev

### Para merge dev -> main (produção)
- `merge-dev-to-main.sh` - Script bash para merge dev para main
- `merge_dev_to_main.py` - Script Python para merge dev para main  
- `protected_files_main.conf` - Arquivos protegidos no merge para main

### Utilitário geral
- `merge-branches.sh` - Script interativo para escolher direção do merge

## Como usar

### Modo fácil (recomendado)

```bash
./scripts/merge-branches.sh
```
Este script interativo permite escolher a direção do merge com confirmações de segurança.

### Modo específico

#### Merge main -> dev (desenvolvimento)

**Bash:**
```bash
./scripts/merge-main-to-dev.sh
```

**Python:**
```bash
python3 scripts/merge_main_to_dev.py
```

#### Merge dev -> main (produção)

**Bash:**
```bash
./scripts/merge-dev-to-main.sh
```

**Python:**
```bash
python3 scripts/merge_dev_to_main.py
```

⚠️ **ATENÇÃO**: Os scripts de merge para main incluem confirmação manual por segurança.

## O que os scripts fazem

1. **Backup**: Fazem backup dos arquivos protegidos antes do merge
2. **Merge**: Executam o merge da `main` para `dev`
3. **Proteção**: Restauram os arquivos protegidos se foram alterados
4. **Verificação**: Verificam se há conflitos e os resolvem automaticamente quando possível

## Arquivos Protegidos

### Para desenvolvimento (main -> dev)
Os arquivos listados em `protected_files.conf` são protegidos:
- `.github/workflows/azure-container-apps.yml` (mantém versão do dev)

### Para produção (dev -> main)  
Os arquivos listados em `protected_files_main.conf` são protegidos:
- `.github/workflows/azure-container-apps.yml` (mantém versão da main)

## Configuração do .gitattributes

O arquivo `.gitattributes` já está configurado com:

```
.github/workflows/azure-container-apps.yml merge=ours
```

**Importante**: Esta configuração funciona diferente dependendo da direção:
- `main -> dev`: "ours" = versão do dev (desenvolvimento)
- `dev -> main`: "ours" = versão da main (produção)

Os scripts adicionam verificações extras para garantir proteção.

## Troubleshooting

Se houver conflitos que não podem ser resolvidos automaticamente, os scripts irão:

1. Mostrar quais arquivos têm conflitos
2. Parar a execução
3. Deixar o repositório em estado de merge para resolução manual

Neste caso, resolva os conflitos manualmente e execute:

```bash
git commit
```

## Adicionando novos arquivos protegidos

### Para desenvolvimento (main -> dev):
1. Adicione o caminho do arquivo em `protected_files.conf`
2. Estes arquivos manterão a versão do **dev**

### Para produção (dev -> main):
1. Adicione o caminho do arquivo em `protected_files_main.conf`  
2. Estes arquivos manterão a versão da **main**

### Para ambos:
Opcionalmente, adicione uma entrada no `.gitattributes`:
```
caminho/do/arquivo merge=ours
```

## Fluxo de trabalho recomendado

1. **Desenvolvimento**: Use `merge-main-to-dev.sh` para sincronizar dev com main
2. **Deploy**: Use `merge-dev-to-main.sh` para levar mudanças para produção
3. **Sempre revise** as mudanças antes do push final para main
