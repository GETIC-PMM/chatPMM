import { v4 as uuidv4 } from 'uuid'
import { createFetchRequest } from '../../../../infrastructure/api/fetch'
import { IMessage, IAudioVideoFile } from '../types/GabiTypes'
import { bodyContructor } from '../utils/GabiUtils'
import { ModelChat } from '../../../../shared/interfaces/ModelChat'
import { QueryClient } from '@tanstack/react-query'

const ID_AGENTE_GABI = 'GABI'

export class GabiService {
    private readonly queryClient: QueryClient

    constructor(queryClient: QueryClient) {
        this.queryClient = queryClient
    }

    // Chamada para o agente Gabi
    async acionaGabi(body: any, chat_id?: string, controller?: AbortController): Promise<ReadableStream<Uint8Array>> {
        const url = chat_id
            ? `/api/v2/agentes/${ID_AGENTE_GABI}/${chat_id}/${chat_id}`
            : `/api/v2/agentes/${ID_AGENTE_GABI}`

        // Se não houver controller, criar um novo AbortController
        const signal = controller ? controller.signal : new AbortController().signal

        const response = await createFetchRequest(body, url, signal)

        if (!response.body) {
            throw new Error('ReadableStream not yet supported in this browser.')
        }

        return response.body
    }

    // Obter modelo selecionado
    async getSelectedModel(): Promise<ModelChat | undefined> {
        const modelList: ModelChat[] | undefined = this.queryClient.getQueryData(['modelChats'])
        return modelList?.find(model => model.selected)
    }

    // Obter modelo selecionado do chat ativo
    getSelectedModelFromActiveChat(activeChat: any): string | undefined {
        if (activeChat && activeChat.mensagens.length > 0) {
            return activeChat.mensagens[activeChat.mensagens.length - 1].parametro_modelo_llm
        }
        return undefined
    }

    handleFileSelect(
        event: any,
        availableFiles: IAudioVideoFile[],
        setSelectedFile: (file: IAudioVideoFile | null) => void
    ): void {
        const fileId = event.target.value
        if (fileId) {
            const file = availableFiles.find(f => f.id === fileId)
            if (file) {
                setSelectedFile(file)
            }
        }
    }

    // Manipular seleção de tipo de arquivo
    async handleFileTypeSelect(
        type: string,
        selectedFile: IAudioVideoFile | null,
        setFileType: (type: string) => void,
        handleRequestAndStreamData: (type: string, fileId: string) => Promise<void>
    ): Promise<void> {
        setFileType(type)

        if (!selectedFile?.id) {
            console.error('ERRO: Tentando processar sem arquivo selecionado!')
            return
        }

        await handleRequestAndStreamData(type, selectedFile.id)
    }

    // Criar nova mensagem
    createMessage(content: string, role: 'USER' | 'ASSISTANT' = 'USER'): IMessage {
        return {
            codigo: uuidv4(),
            conteudo: content,
            papel: role,
            data_envio: new Date()
        }
    }

    // Construir body da requisição
    buildRequestBody(
        prompt: string,
        arquivo_selecionado: string,
        selectedModel: ModelChat | undefined,
        temperatura: number,
        contextualizacao: number,
        promptSistema?: string,
        correlacaoChamadaId?: string
    ) {
        return bodyContructor(
            prompt,
            arquivo_selecionado,
            selectedModel,
            temperatura,
            contextualizacao,
            promptSistema,
            correlacaoChamadaId
        )
    }
}
