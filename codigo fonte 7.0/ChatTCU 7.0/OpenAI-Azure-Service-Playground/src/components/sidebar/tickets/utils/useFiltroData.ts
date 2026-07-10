import { useState, useCallback } from 'react'
import type { Dayjs } from 'dayjs'

interface UseFiltroDataOptions {
    minDate?: Dayjs
    maxDate?: Dayjs
}

interface UseFiltroDataReturn {
    periodoInicial: Dayjs | null
    periodoFinal: Dayjs | null
    periodoInicialAplicado: string | undefined
    periodoFinalAplicado: string | undefined
    erroDataInicial: string
    erroDataFinal: string
    handleChangePeriodoInicial: (value: Dayjs | null) => void
    handleChangePeriodoFinal: (value: Dayjs | null) => void
    handleLimparDataInicial: () => void
    handleLimparDataFinal: () => void
    handleAplicarFiltros: () => void
    filtrosDesabilitados: boolean
}

export const useFiltroData = (options: UseFiltroDataOptions = {}): UseFiltroDataReturn => {
    const { minDate, maxDate } = options

    const [periodoInicial, setPeriodoInicial] = useState<Dayjs | null>(null)
    const [periodoFinal, setPeriodoFinal] = useState<Dayjs | null>(null)
    const [periodoInicialAplicado, setPeriodoInicialAplicado] = useState<string | undefined>(undefined)
    const [periodoFinalAplicado, setPeriodoFinalAplicado] = useState<string | undefined>(undefined)
    const [erroDataInicial, setErroDataInicial] = useState('')
    const [erroDataFinal, setErroDataFinal] = useState('')

    const validarData = (value: Dayjs | null, tipo: 'inicial' | 'final', outraData: Dayjs | null): string => {
        if (!value) return ''
        if (!value.isValid()) return 'Data inválida'
        if (minDate && value.isBefore(minDate, 'day')) return `Data mínima: ${minDate.format('DD/MM/YYYY')}`
        if (maxDate && value.isAfter(maxDate, 'day')) return `Data máxima: ${maxDate.format('DD/MM/YYYY')}`
        if (tipo === 'final' && outraData && value.isBefore(outraData, 'day')) {
            return 'Data final não pode ser anterior à data inicial'
        }
        return ''
    }

    const handleChangePeriodoInicial = useCallback(
        (value: Dayjs | null) => {
            setPeriodoInicial(value)

            if (!value) {
                setErroDataInicial('')
                setPeriodoInicialAplicado(undefined)
                return
            }

            setErroDataInicial(validarData(value, 'inicial', periodoFinal))

            // Revalida final se necessário
            if (periodoFinal) {
                setErroDataFinal(validarData(periodoFinal, 'final', value))
            }
        },
        [periodoFinal, minDate, maxDate]
    )

    const handleChangePeriodoFinal = useCallback(
        (value: Dayjs | null) => {
            setPeriodoFinal(value)

            if (!value) {
                setErroDataFinal('')
                setPeriodoFinalAplicado(undefined)
                return
            }

            setErroDataFinal(validarData(value, 'final', periodoInicial))
        },
        [periodoInicial, minDate, maxDate]
    )

    const handleLimparDataInicial = useCallback(() => {
        setPeriodoInicial(null)
        setPeriodoInicialAplicado(undefined)
        setErroDataInicial('')
        if (periodoFinal) {
            setErroDataFinal(validarData(periodoFinal, 'final', null))
        }
    }, [periodoFinal, minDate, maxDate])

    const handleLimparDataFinal = useCallback(() => {
        setPeriodoFinal(null)
        setPeriodoFinalAplicado(undefined)
        setErroDataFinal('')
    }, [])

    const handleAplicarFiltros = useCallback(() => {
        if (erroDataInicial || erroDataFinal) return

        setPeriodoInicialAplicado(periodoInicial ? periodoInicial.format('YYYY-MM-DD') : undefined)
        setPeriodoFinalAplicado(periodoFinal ? periodoFinal.format('YYYY-MM-DD') : undefined)
    }, [erroDataInicial, erroDataFinal, periodoInicial, periodoFinal])

    const filtrosDesabilitados = !periodoInicial && !periodoFinal

    return {
        periodoInicial,
        periodoFinal,
        periodoInicialAplicado,
        periodoFinalAplicado,
        erroDataInicial,
        erroDataFinal,
        handleChangePeriodoInicial,
        handleChangePeriodoFinal,
        handleLimparDataInicial,
        handleLimparDataFinal,
        handleAplicarFiltros,
        filtrosDesabilitados
    }
}
