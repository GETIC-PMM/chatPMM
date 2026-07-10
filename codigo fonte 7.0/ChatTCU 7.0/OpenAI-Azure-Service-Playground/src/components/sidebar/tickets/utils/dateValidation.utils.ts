import moment from 'moment'

//Aplica máscara DD/MM/AAAA em um valor digitado

export const aplicarMascaraData = (value: string): string => {
    const apenasNumeros = value.replace(/\D/g, '')

    if (apenasNumeros.length <= 2) {
        return apenasNumeros
    } else if (apenasNumeros.length <= 4) {
        return `${apenasNumeros.slice(0, 2)}/${apenasNumeros.slice(2)}`
    } else {
        return `${apenasNumeros.slice(0, 2)}/${apenasNumeros.slice(2, 4)}/${apenasNumeros.slice(4, 8)}`
    }
}

// Valida se uma data é válida
export const validarData = (dataString: string): boolean => {
    if (dataString.length !== 10) return false

    const [dia, mes, ano] = dataString.split('/').map(Number)

    if (!dia || !mes || !ano) return false
    if (dia < 1 || dia > 31) return false
    if (mes < 1 || mes > 12) return false
    if (ano < 1900 || ano > 2100) return false

    const data = moment(
        `${ano}-${mes.toString().padStart(2, '0')}-${dia.toString().padStart(2, '0')}`,
        'YYYY-MM-DD',
        true
    )
    return data.isValid()
}

//Converte data DD/MM/AAAA para YYYY-MM-DD (formato da API)
export const converterParaFormatoAPI = (dataString: string): string | undefined => {
    if (!dataString || dataString.length !== 10) return undefined

    const [dia, mes, ano] = dataString.split('/')
    return `${ano}-${mes}-${dia}`
}

export const compararDatas = (dataInicial: string, dataFinal: string): boolean => {
    if (!dataInicial || !dataFinal) return true
    if (dataInicial.length !== 10 || dataFinal.length !== 10) return true

    const dateInicial = moment(converterParaFormatoAPI(dataInicial), 'YYYY-MM-DD')
    const dateFinal = moment(converterParaFormatoAPI(dataFinal), 'YYYY-MM-DD')

    return dateFinal.isSameOrAfter(dateInicial)
}

export const formatarData = (dateString: string): string => {
    return moment(dateString).format('DD/MM/YYYY')
}

export const validarDataInicial = (data: string): string => {
    if (data.length === 0) return ''
    if (data.length < 10) return ''
    if (!validarData(data)) return 'Data inválida'
    return ''
}

export const validarDataFinal = (dataInicial: string, dataFinal: string): string => {
    if (dataFinal.length === 0) return ''
    if (dataFinal.length < 10) return ''
    if (!validarData(dataFinal)) return 'Data inválida'
    if (dataInicial.length === 10 && !compararDatas(dataInicial, dataFinal)) {
        return 'Data final não pode ser anterior à data inicial'
    }
    return ''
}
