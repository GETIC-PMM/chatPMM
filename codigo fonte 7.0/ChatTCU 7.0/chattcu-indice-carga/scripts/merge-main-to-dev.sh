#!/bin/bash

# Script para fazer merge da main para dev protegendo o arquivo azure-container-apps.yml
# Uso: ./scripts/merge-main-to-dev.sh

set -e  # Para no primeiro erro

echo "🔄 Iniciando merge da main para dev..."

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Função para imprimir mensagens coloridas
print_info() {
    echo -e "${YELLOW}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Verifica se estamos em um repositório git
if [ ! -d ".git" ]; then
    print_error "Este não é um repositório git!"
    exit 1
fi

# Backup do arquivo que deve ser protegido
PROTECTED_FILE=".github/workflows/azure-container-apps.yml"
BACKUP_FILE="/tmp/azure-container-apps.yml.backup"

print_info "Fazendo backup do arquivo protegido..."
if [ -f "$PROTECTED_FILE" ]; then
    cp "$PROTECTED_FILE" "$BACKUP_FILE"
    print_success "Backup criado em $BACKUP_FILE"
else
    print_error "Arquivo $PROTECTED_FILE não encontrado!"
    exit 1
fi

# Verifica se estamos na branch dev
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "dev" ]; then
    print_info "Mudando para a branch dev..."
    git checkout dev
fi

# Muda para main para fazer o merge
print_info "Mudando para branch main..."
git checkout main

# Volta para dev
print_info "Voltando para branch dev..."
git checkout dev

# Faz o merge
print_info "Fazendo merge da main para dev..."
if git merge main --no-edit; then
    print_success "Merge realizado com sucesso!"
else
    print_error "Houve conflitos durante o merge. Resolvendo automaticamente..."
    
    # Se houve conflito no arquivo protegido, restaura do backup
    if git status --porcelain | grep -q "$PROTECTED_FILE"; then
        print_info "Restaurando arquivo protegido do backup..."
        cp "$BACKUP_FILE" "$PROTECTED_FILE"
        git add "$PROTECTED_FILE"
    fi
    
    # Verifica se ainda há conflitos
    if git status --porcelain | grep -q "^UU\|^AA\|^DD"; then
        print_error "Ainda há conflitos que precisam ser resolvidos manualmente:"
        git status --porcelain | grep "^UU\|^AA\|^DD"
        print_info "Resolva os conflitos e execute: git commit"
        exit 1
    fi
    
    # Commita as resoluções
    git commit --no-edit
    print_success "Conflitos resolvidos e merge commitado!"
fi

# Verifica se o arquivo protegido mudou e restaura se necessário
if ! cmp -s "$PROTECTED_FILE" "$BACKUP_FILE"; then
    print_info "Arquivo protegido foi alterado durante o merge. Restaurando..."
    cp "$BACKUP_FILE" "$PROTECTED_FILE"
    git add "$PROTECTED_FILE"
    git commit -m "Restaura arquivo azure-container-apps.yml protegido"
    print_success "Arquivo protegido restaurado!"
else
    print_success "Arquivo protegido mantido intacto!"
fi

# Limpa o backup
rm -f "$BACKUP_FILE"

print_success "Merge concluído! Branch dev atualizada com proteção do arquivo azure-container-apps.yml"
print_info "Para enviar as mudanças: git push origin dev"
