import { IFile, IAudioVideoFile } from '../types/GabiTypes'
import { ModelChat } from '../../../../shared/interfaces/ModelChat'

// Função para gerar um ID consistente baseado no conteúdo da mensagem de erro
export const createErrorId = (errorMessage: string): string => {
    // Hash simples para gerar o mesmo ID para o mesmo texto de erro
    let hash = 0
    for (let i = 0; i < errorMessage.length; i++) {
        const char = errorMessage.charCodeAt(i)
        hash = (hash << 5) - hash + char
        hash = hash & hash // Converter para um inteiro de 32 bits
    }
    return `err-${hash}`
}

// Função auxiliar para verificar se é arquivo de áudio ou vídeo
export const isAudioOrVideoFile = (file: IFile): boolean => {
    // Verificar pelo tipo_midia (se disponível)
    if (file.tipo_midia) {
        return file.tipo_midia.toLowerCase().includes('audio') || file.tipo_midia.toLowerCase().includes('video')
    }

    // Verificar pela extensão do nome do arquivo
    const audioExtensions = ['.mp3', '.wav', '.ogg', '.m4a', '.aac', '.flac']
    const videoExtensions = ['.mp4', '.avi', '.mov', '.wmv', '.mkv', '.webm']
    const extensions = [...audioExtensions, ...videoExtensions]

    if (file.nome) {
        const lowerName = file.nome.toLowerCase()
        return extensions.some(ext => lowerName.endsWith(ext))
    }

    return false
}

// Função para construir o body da requisição
export const bodyContructor = (
    conteudo: string,
    arquivo_selecionado: string,
    modelo_selecionado: ModelChat | undefined,
    temperatura: number,
    top_documentos: number,
    prompt_sistema?: string,
    correlacaoChamadaId?: string | undefined
) => {
    return {
        stream: true,
        prompt_usuario: conteudo,
        prompt_sistema: prompt_sistema ?? '',
        arquivos_selecionados: [arquivo_selecionado],
        arquivos_selecionados_prontos: [arquivo_selecionado],
        temperature: temperatura,
        top_documento: top_documentos,
        llm: modelo_selecionado?.name,
        incluir_steps: true,
        correlacao_chamada_id: correlacaoChamadaId ?? undefined
    }
}

// Função para agrupar arquivos por pasta
export const groupFilesByFolder = (files: IAudioVideoFile[]): { [key: string]: IAudioVideoFile[] } => {
    return files.reduce((acc, file) => {
        if (!acc[file.folder]) {
            acc[file.folder] = []
        }
        acc[file.folder].push(file)
        return acc
    }, {} as { [key: string]: IAudioVideoFile[] })
}
