export interface AgentModel {
    labelAgente: string
    valueAgente: string | undefined
    selected: boolean
    disabled?: boolean
    quebraGelo: string[]
    autor: string
    descricao: string
    icon: any
    instrucoes?: string
}
