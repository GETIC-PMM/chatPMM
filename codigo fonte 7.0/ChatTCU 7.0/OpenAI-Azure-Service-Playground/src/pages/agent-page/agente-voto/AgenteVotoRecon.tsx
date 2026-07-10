import React from 'react'
import { IDocumentoVotePartProcess } from 'src/shared/interfaces/AgentPageInterfaces'

import Message from '../../../components/chat-box/message/Message'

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
        'Olá! **Eu sou o agente de Voto Recon**,' +
        ' seu assistente especializado em elaborar minutas de voto de recurso de reconsideração' +
        ' com base em peças extraídas do processo. A minha aplicação se restringe a situações em que se pretende adotar' +
        ' no voto entendimento convergente com o que consta dos pareceres já existentes nos autos.\n\n' +
        '**Agora, para começar, informe o número de processo.**',
    papel: 'SYSTEM',
    arquivos_busca: 'Agente',
    agent_id: 'voto'
}

const AgenteVotoRecon: React.FC<any> = props => {
    return null
}

export default AgenteVotoRecon
