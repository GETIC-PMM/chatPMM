import React from 'react'
import Message from '../../../components/chat-box/message/Message'
import { IDocumentoVotePartProcess } from 'src/shared/interfaces/AgentPageInterfaces'
interface Message {
    id?: number
    conteudo: string
    papel: 'USER' | 'ASSISTANT' | 'SYSTEM'
    arquivos_busca?: string
    codigo?: string
    chat_id?: string
    node_name?: string
    pecas_processo?: IDocumentoVotePartProcess[]
    raciocinio?: string
    agent_id?: string
}
export const MENSAGEM_INICIAL_AGENTE: Message = {
    id: 0,
    conteudo:
        'Olá! **Eu sou o agente Minuta de Acórdão de Relação**, ' +
        'seu assistente especializado em elaborar minuta de acórdão ' +
        'de relação com base em peças extraídas do processo.\n\n' +
        '**Agora, para começar, informe o número de processo.**',
    papel: 'SYSTEM',
    arquivos_busca: 'Agente',
    agent_id: 'acordao'
}

const AgenteVotoAcordaoRelacao: React.FC<any> = props => {
    return null
}

export default AgenteVotoAcordaoRelacao
