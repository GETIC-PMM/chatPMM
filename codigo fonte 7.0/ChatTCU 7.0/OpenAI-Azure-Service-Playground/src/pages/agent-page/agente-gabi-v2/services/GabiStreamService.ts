import { AlertColor } from '@mui/material'
import { IChunkResponse } from '../../../../shared/interfaces/AgentPageInterfaces'
import { EChunkResponseType } from '../../../../shared/enums/AgentPageEnums'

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
    handleAlert: (severity: AlertColor | undefined, MessageToast: string, duration?: number) => void,
    extrairSteps?: (groupedResponse: any) => void
) => {
    // Agrupar os chunks por tipo de mensagem
    const groupedResponse = parsedResponse.reduce((acc, item) => {
        if (!acc[item.type_msg]) {
            acc[item.type_msg] = []
        }
        acc[item.type_msg].push(item)
        return acc
    }, {} as { [key: string]: any[] })

    // Atualizar o mapa de respostas
    setResponseMap(groupedResponse)

    // Executar os processadores na sequência correta
    adicionarMensagensChatContent(groupedResponse)
    extrairMetadata(groupedResponse)
    adicionarMensagensAlerta(groupedResponse, handleAlert)
    if (extrairSteps) extrairSteps(groupedResponse)
}
