# Processamento dos repositórios do ChatTCU
$releaseDate = "2026-05-13"
$version = "7.0"


# Função para processar um repositório: clone, buscar commit por data e limpeza
function Process-Repository {
    param(
        [Parameter(Mandatory=$true)]
        [string]$RepositoryName,
        
        [Parameter(Mandatory=$true)]
        [string]$Date
    )
    
    Write-Host "Processando repositório: $RepositoryName"
    
    # Clone do repositório
    git clone "git@github.com:TCU-TI/$RepositoryName.git"
    
    # Buscar o último commit até a data especificada
    $commitHash = git -C $RepositoryName log --until="$Date 23:59:59" --format="%H" -n 1
    
    if ([string]::IsNullOrEmpty($commitHash)) {
        Write-Warning "Nenhum commit encontrado até $Date no repositório $RepositoryName. Usando o último commit disponível."
        $commitHash = git -C $RepositoryName log --format="%H" -n 1
    }

    Write-Host "Commit selecionado: $commitHash"
    
    # Reset para commit específico
    git -C $RepositoryName reset --hard $commitHash
    
    # Remove diretório .git
    Remove-Item "$RepositoryName\.git" -Force -Recurse -Confirm:$false
}

# Função para criar arquivo ZIP com os repositórios especificados
function Create-Archive {
    param(
        [Parameter(Mandatory=$true)]
        [string[]]$Repositories,
        
        [Parameter(Mandatory=$true)]
        [string]$ZipFileName
    )
    
    Write-Host "Criando arquivo: $ZipFileName"
    
    $compress = @{
        Path = $Repositories
        CompressionLevel = "Optimal"
        DestinationPath = $ZipFileName
    }
    Compress-Archive @compress
    
    # Remove os diretórios após criar o ZIP
    foreach ($repo in $Repositories) {
        Write-Host "Removendo diretório: $repo"
        Remove-Item $repo -Force -Recurse -Confirm:$false
    }
}

# Backend - último commit até $releaseDate - Release do ChatTCU $version
Process-Repository -RepositoryName "OpenAI-Azure-Service" -Date $releaseDate

# Limpeza específica do backend (remoção de arquivos .deb)
Remove-Item "OpenAI-Azure-Service\resources\*deb*" -Force

# Frontend - último commit até $releaseDate - Release do ChatTCU $version
Process-Repository -RepositoryName "OpenAI-Azure-Service-Playground" -Date $releaseDate

# Criar ZIP com backend e frontend
Create-Archive -Repositories @("OpenAI-Azure-Service", "OpenAI-Azure-Service-Playground") -ZipFileName "ChatTCU $version.zip"

# Infra Azure - último commit até $releaseDate - Release do ChatTCU $version
Process-Repository -RepositoryName "chattcu-infra-azure" -Date $releaseDate

# Criar ZIP da infra Azure
Create-Archive -Repositories @("chattcu-infra-azure") -ZipFileName "Infra Nuvem ChatTCU $version.zip"

# ChatTCU Gabi - último commit até $releaseDate - Release do ChatTCU $version
Process-Repository -RepositoryName "chattcu-gabi" -Date $releaseDate

# Criar ZIP do Gabi
Create-Archive -Repositories @("chattcu-gabi") -ZipFileName "ChatTCU Gabi $version.zip"

# ChatTCU Índice Carga - último commit até $releaseDate - Release do ChatTCU $version
Process-Repository -RepositoryName "chattcu-indice-carga" -Date $releaseDate

# Criar ZIP do Índice Carga
Create-Archive -Repositories @("chattcu-indice-carga") -ZipFileName "ChatTCU Indice Carga $version.zip"
