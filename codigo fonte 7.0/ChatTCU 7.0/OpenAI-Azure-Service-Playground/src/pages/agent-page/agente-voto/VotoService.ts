import { AlertColor } from '@mui/material'
import getAccesToken from '../../../infrastructure/api/access_token'
import { IChunkResponse } from '../../../shared/interfaces/AgentPageInterfaces'
import { EChunkResponseType } from '../../../shared/enums/AgentPageEnums'

export const adicionarMensagensAlerta = (
    parsedResponse: any,
    handleAlert: (severity: AlertColor | undefined, MessageToast: string, duration?: number) => void
) => {
    const alertMessages = parsedResponse[EChunkResponseType.MESSAGE]
    if (alertMessages) {
        alertMessages.forEach((message: IChunkResponse) => {
            const status =
                message.status_node &&
                ['success', 'info', 'warning', 'error'].includes(message.status_node.toLowerCase())
                    ? message.status_node.toLowerCase()
                    : 'info'
            handleAlert(status as 'success' | 'info' | 'warning' | 'error', message.content)
        })
    }
}

export const agruparChuncksPorTipo = (
    parsedResponse: IChunkResponse[],
    setResponseMap: (
        value: React.SetStateAction<{
            [key: string]: any[]
        }>
    ) => void,
    adicionarMensagensChatContent: (groupedResponse: any) => void,
    extrairMetadata: (groupedResponse: any) => void,
    handleAlert: (severity: AlertColor | undefined, MessageToast: string, duration?: number) => void
) => {
    const groupedResponse = parsedResponse.reduce((acc, item) => {
        if (!acc[item.type_msg]) {
            acc[item.type_msg] = []
        }
        acc[item.type_msg].push(item)
        return acc
    }, {})
    setResponseMap(groupedResponse)
    adicionarMensagensChatContent(groupedResponse)
    extrairMetadata(groupedResponse)
    adicionarMensagensAlerta(groupedResponse, handleAlert)
}

export const acionarVoto = async (body: any, chat_id: any, threadIdCheckpoint?: string | null) => {
    let url = chat_id
        ? `${process.env.REACT_APP_BACK_ENDPOINT}/api/v1/vote/${chat_id}`
        : `${process.env.REACT_APP_BACK_ENDPOINT}/api/v1/vote/`
    if (threadIdCheckpoint) {
        const separator = url.includes('?') ? '&' : '?'
        url += `${separator}thread_id_checkpoint=${threadIdCheckpoint}`
    }
    const accessToken = await getAccesToken()
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${accessToken}`,
            'X-Client-App': 'chat-tcu-playground'
        },
        body: body
    })

    if (!response.body) {
        throw new Error('ReadableStream not yet supported in this browser.')
    }

    return response.body
}

export const bodyBuilder = (
    threadIdCheckpoint: string | null,
    stream: boolean,
    prompt_usuario: string,
    parametro_modelo_llm?: string,
    correlacao_chamada_id?: string,
    tipo_geracao: string | undefined = undefined
) => {
    return JSON.stringify({
        thread_id_checkpoint: threadIdCheckpoint,
        stream: stream,
        prompt_usuario: prompt_usuario,
        parametro_modelo_llm: parametro_modelo_llm,
        correlacao_chamada_id: correlacao_chamada_id,
        tipo_geracao: tipo_geracao,
        incluir_steps: true
    })
}

export const getFakeStream = async () => {
    const data = [
        'data: {"type_msg": "STEPS", "node_name": "CheckAnswerHumanDocsNode", "status_node": "BEGIN", "content": "Analisando reposta do usu\u00e1rio, quanto as pe\u00e7as."}\n\n',
        'data: {"type_msg": "STEPS", "node_name": "GenerateVoteNode", "status_node": "BEGIN", "content": "Gerando voto."}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "V"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "OTO"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "\n\n"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "Tr"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ata"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "-se"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " de"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " recurso"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " de"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " reconsider"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "a\u00e7\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " inter"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "posto"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " no"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " \u00e2mbito"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " da"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Tom"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ada"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " de"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Cont"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "as"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Especial"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " n\u00ba"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " "}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "012"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "."}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "213"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "/"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "202"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "2"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "-"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "5"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": ","}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " instaur"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ada"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " em"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " desf"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "avor"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " de"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Vir"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "gol"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ino"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Jos\u00e9"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " da"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Silva"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Neto"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " e"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Anal"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ice"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Silva"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Martins"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": ","}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " em"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " raz\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " da"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " n\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " compro"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "va\u00e7\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " da"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " regular"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " aplica\u00e7\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " dos"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " recursos"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " rep"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ass"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ados"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " pelo"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Fundo"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Nacional"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " de"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Sa\u00fade"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " \u2013"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " MS"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "."}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " Conforme"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " instru"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "\u00e7\u00e3o"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " process"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ual"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " acost"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": "ada"}\n\n',
        'data: {"type_msg": "CHAT_CONTENT", "node_name": "generate_vote", "status_node": "STREAMING", "content": " aos"}\n\n'
    ]

    let index = 0

    return new ReadableStream({
        start(controller) {
            function push() {
                if (index < data.length) {
                    controller.enqueue(new TextEncoder().encode(data[index]))
                    index++
                    setTimeout(push, 100)
                } else {
                    controller.close()
                }
            }
            push()
        }
    })
}
