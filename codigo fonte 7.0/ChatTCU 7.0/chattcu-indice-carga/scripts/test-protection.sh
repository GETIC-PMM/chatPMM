#!/bin/bash

# Script de teste para demonstrar a proteção do arquivo azure-container-apps.yml

echo "🧪 TESTE: Demonstrando proteção do arquivo azure-container-apps.yml"
echo ""
echo "📋 Situação atual:"
echo "Branch atual: $(git branch --show-current)"
echo ""

# Mostra diferenças no arquivo entre as branches
echo "🔍 Diferenças no arquivo azure-container-apps.yml entre main e dev:"
git diff main dev -- .github/workflows/azure-container-apps.yml || echo "Sem diferenças ou erro no diff"

echo ""
echo "✅ O script de merge irá:"
echo "1. Fazer backup do arquivo na branch de destino"
echo "2. Executar o merge"
echo "3. SEMPRE restaurar o arquivo original da branch de destino"
echo "4. Fazer commit da restauração se necessário"
echo ""
echo "🛡️ Isso garante que:"
echo "- Na branch DEV: o arquivo mantém a configuração de desenvolvimento"
echo "- Na branch MAIN: o arquivo mantém a configuração de produção"
