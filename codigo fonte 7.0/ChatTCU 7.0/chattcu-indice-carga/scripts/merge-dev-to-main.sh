#!/bin/bash

# Script para fazer merge da dev para main protegendo arquivos específicos
# Uso: ./scripts/merge-dev-to-main.sh

set -e  # Para no primeiro erro

echo "🔄 Iniciando merge da dev para main..."

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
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

print_warning() {
    echo -e "${BLUE}⚠️  $1${NC}"
}

# Verifica se estamos em um repositório git
if [ ! -d ".git" ]; then
    print_error "Este não é um repositório git!"
    exit 1
fi

# Arquivos que devem manter a versão da main (produção)
PROTECTED_FILES=(
    ".github/workflows/azure-container-apps.yml"
    # Adicione outros arquivos de produção aqui se necessário
)

# Diretório temporário para backups
BACKUP_DIR="/tmp/merge_dev_to_main_backup_$$"
mkdir -p "$BACKUP_DIR"

print_info "Fazendo backup dos arquivos de produção..."
for file in "${PROTECTED_FILES[@]}"; do
    if [ -f "$file" ]; then
        cp "$file" "$BACKUP_DIR/$(basename "$file")"
        print_success "Backup criado: $file"
    else
        print_warning "Arquivo não encontrado: $file"
    fi
done

# Verifica se estamos na branch main
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "main" ]; then
    print_info "Mudando para a branch main..."
    git checkout main
fi

# Muda para dev para verificar
print_info "Verificando branch dev..."
git checkout dev

# Volta para main
print_info "Voltando para branch main..."
git checkout main

# Confirma que queremos fazer o merge para produção
print_warning "ATENÇÃO: Você está fazendo merge para a branch MAIN (produção)!"
read -p "Tem certeza que deseja continuar? (s/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Ss]$ ]]; then
    print_info "Operação cancelada pelo usuário"
    rm -rf "$BACKUP_DIR"
    exit 0
fi

# Faz o merge
print_info "Fazendo merge da dev para main..."
if git merge dev --no-edit; then
    print_success "Merge realizado com sucesso!"
else
    print_error "Houve conflitos durante o merge. Resolvendo automaticamente..."
    
    # Restaura arquivos protegidos se houve conflito
    for file in "${PROTECTED_FILES[@]}"; do
        if git status --porcelain | grep -q "$file"; then
            backup_file="$BACKUP_DIR/$(basename "$file")"
            if [ -f "$backup_file" ]; then
                print_info "Restaurando arquivo de produção: $file"
                cp "$backup_file" "$file"
                git add "$file"
            fi
        fi
    done
    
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

# SEMPRE verifica e restaura arquivos protegidos após o merge
print_info "Verificando se arquivos de produção foram alterados..."
FILES_RESTORED=false
for file in "${PROTECTED_FILES[@]}"; do
    backup_file="$BACKUP_DIR/$(basename "$file")"
    if [ -f "$file" ] && [ -f "$backup_file" ]; then
        if ! cmp -s "$file" "$backup_file"; then
            print_info "Arquivo de produção foi alterado: $file. Restaurando..."
            cp "$backup_file" "$file"
            FILES_RESTORED=true
        else
            print_success "Arquivo de produção mantido: $file"
        fi
    fi
done

if [ "$FILES_RESTORED" = true ]; then
    git add "${PROTECTED_FILES[@]}"
    git commit -m "Restaura arquivos de configuração de produção após merge"
    print_success "Arquivos de produção restaurados!"
else
    print_success "Todos os arquivos de produção mantidos intactos!"
fi

# Limpa backups
rm -rf "$BACKUP_DIR"

print_success "Merge dev -> main concluído com proteção de arquivos de produção!"
print_warning "IMPORTANTE: Revise as mudanças antes de fazer push para produção"
print_info "Para enviar as mudanças: git push origin main"
