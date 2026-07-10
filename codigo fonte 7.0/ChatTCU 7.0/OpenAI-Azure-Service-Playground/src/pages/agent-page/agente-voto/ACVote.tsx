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
    id: 1,
    conteudo:
        'Olá! **Eu sou o agente de Acompanhamento Consolidado**, ' +
        'seu assistente para apoiar o processo de elaboração do voto. ' +
        'Esse processo ocorre em **duas etapas**: primeiro, gero o **Histórico**; ' +
        'depois, gero as **Razões a Decidir / Decisão**, sempre com base nas peças do processo selecionadas.\n\n' +
        'Você poderá **revisar** e **solicitar ajustes** tanto no Histórico quanto na Decisão. ' +
        'Quando você **aprovar o Histórico**, a **Decisão será gerada automaticamente** para que você também possa revisá-la ou aprová-la.\n\n' +
        'Todo o conteúdo gerado **passará pela sua revisão antes de ser gerado oficialmente.\n\n' +
        '**Agora, para começar, informe o número de processo.**',
    papel: 'SYSTEM',
    arquivos_busca: 'Agente',
    agent_id: 'ac'
}

const ACVote: React.FC<any> = props => {
    return null
}
export default ACVote
