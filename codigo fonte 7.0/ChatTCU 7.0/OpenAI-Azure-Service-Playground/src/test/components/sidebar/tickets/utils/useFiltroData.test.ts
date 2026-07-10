import { renderHook, act } from '@testing-library/react'
import dayjs, { Dayjs } from 'dayjs'
import { useFiltroData } from 'src/components/sidebar/tickets/utils/useFiltroData'

const d = (dateStr: string): Dayjs => dayjs(dateStr)

describe('useFiltroData', () => {
    it('inicia com todos os valores vazios', () => {
        const { result } = renderHook(() => useFiltroData())

        expect(result.current.periodoInicial).toBeNull()
        expect(result.current.periodoFinal).toBeNull()
        expect(result.current.periodoInicialAplicado).toBeUndefined()
        expect(result.current.periodoFinalAplicado).toBeUndefined()
        expect(result.current.erroDataInicial).toBe('')
        expect(result.current.erroDataFinal).toBe('')
        expect(result.current.filtrosDesabilitados).toBe(true)
    })

    describe('handleChangePeriodoInicial', () => {
        it('define a data inicial sem erro quando data válida', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-15'))
            })

            expect(result.current.periodoInicial?.format('YYYY-MM-DD')).toBe('2024-06-15')
            expect(result.current.erroDataInicial).toBe('')
            expect(result.current.filtrosDesabilitados).toBe(false)
        })

        it('limpa erro e período aplicado quando null é passado', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-15'))
            })
            act(() => {
                result.current.handleChangePeriodoInicial(null)
            })

            expect(result.current.periodoInicial).toBeNull()
            expect(result.current.periodoInicialAplicado).toBeUndefined()
            expect(result.current.erroDataInicial).toBe('')
        })

        it('retorna erro quando data é anterior ao minDate', () => {
            const { result } = renderHook(() => useFiltroData({ minDate: d('2024-01-01') }))

            act(() => {
                result.current.handleChangePeriodoInicial(d('2023-12-31'))
            })

            expect(result.current.erroDataInicial).toContain('Data mínima')
        })

        it('retorna erro quando data é posterior ao maxDate', () => {
            const { result } = renderHook(() => useFiltroData({ maxDate: d('2024-12-31') }))

            act(() => {
                result.current.handleChangePeriodoInicial(d('2025-01-01'))
            })

            expect(result.current.erroDataInicial).toContain('Data máxima')
        })

        it('revalida a data final quando a inicial muda', () => {
            const { result } = renderHook(() => useFiltroData())

            // Define final em jan/2024
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-10'))
            })
            // Define inicial em fev/2024 (posterior ao final) → final fica inválido
            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-02-01'))
            })

            expect(result.current.erroDataFinal).toContain('Data final não pode ser anterior')
        })
    })

    describe('handleChangePeriodoFinal', () => {
        it('define a data final sem erro quando válida e após a inicial', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-01-01'))
            })
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-31'))
            })

            expect(result.current.periodoFinal?.format('YYYY-MM-DD')).toBe('2024-01-31')
            expect(result.current.erroDataFinal).toBe('')
        })

        it('retorna erro quando final é antes da inicial', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-01'))
            })
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-05-01'))
            })

            expect(result.current.erroDataFinal).toContain('Data final não pode ser anterior')
        })

        it('limpa estado quando null é passado', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-31'))
            })
            act(() => {
                result.current.handleChangePeriodoFinal(null)
            })

            expect(result.current.periodoFinal).toBeNull()
            expect(result.current.periodoFinalAplicado).toBeUndefined()
            expect(result.current.erroDataFinal).toBe('')
        })

        it('retorna erro quando data é posterior ao maxDate', () => {
            const { result } = renderHook(() => useFiltroData({ maxDate: d('2024-12-31') }))

            act(() => {
                result.current.handleChangePeriodoFinal(d('2025-06-01'))
            })

            expect(result.current.erroDataFinal).toContain('Data máxima')
        })
    })

    describe('handleLimparDataInicial', () => {
        it('limpa a data inicial e seus estados', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-01'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })
            act(() => {
                result.current.handleLimparDataInicial()
            })

            expect(result.current.periodoInicial).toBeNull()
            expect(result.current.periodoInicialAplicado).toBeUndefined()
            expect(result.current.erroDataInicial).toBe('')
        })

        it('revalida data final após limpar inicial', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-10'))
            })
            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-02-01'))
            })

            act(() => {
                result.current.handleLimparDataInicial()
            })

            expect(result.current.erroDataFinal).toBe('')
        })
    })

    describe('handleLimparDataFinal', () => {
        it('limpa a data final e seus estados', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-31'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })
            act(() => {
                result.current.handleLimparDataFinal()
            })

            expect(result.current.periodoFinal).toBeNull()
            expect(result.current.periodoFinalAplicado).toBeUndefined()
            expect(result.current.erroDataFinal).toBe('')
        })
    })

    describe('handleAplicarFiltros', () => {
        it('aplica os filtros formatando as datas como YYYY-MM-DD', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-01'))
            })
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-06-30'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })

            expect(result.current.periodoInicialAplicado).toBe('2024-06-01')
            expect(result.current.periodoFinalAplicado).toBe('2024-06-30')
        })

        it('aplica filtros com apenas data inicial', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-01'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })

            expect(result.current.periodoInicialAplicado).toBe('2024-06-01')
            expect(result.current.periodoFinalAplicado).toBeUndefined()
        })

        it('não aplica quando há erro de data inicial', () => {
            const { result } = renderHook(() => useFiltroData({ minDate: d('2024-01-01') }))

            act(() => {
                result.current.handleChangePeriodoInicial(d('2023-12-01'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })

            expect(result.current.periodoInicialAplicado).toBeUndefined()
        })

        it('não aplica quando há erro de data final', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-06-15'))
            })
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-06-01'))
            })
            act(() => {
                result.current.handleAplicarFiltros()
            })

            expect(result.current.periodoFinalAplicado).toBeUndefined()
        })

        it('aplica undefined para datas não preenchidas', () => {
            const { result } = renderHook(() => useFiltroData())

            act(() => {
                result.current.handleAplicarFiltros()
            })

            expect(result.current.periodoInicialAplicado).toBeUndefined()
            expect(result.current.periodoFinalAplicado).toBeUndefined()
        })
    })

    describe('filtrosDesabilitados', () => {
        it('é true quando nenhuma data está preenchida', () => {
            const { result } = renderHook(() => useFiltroData())
            expect(result.current.filtrosDesabilitados).toBe(true)
        })

        it('é false quando data inicial está preenchida', () => {
            const { result } = renderHook(() => useFiltroData())
            act(() => {
                result.current.handleChangePeriodoInicial(d('2024-01-01'))
            })
            expect(result.current.filtrosDesabilitados).toBe(false)
        })

        it('é false quando data final está preenchida', () => {
            const { result } = renderHook(() => useFiltroData())
            act(() => {
                result.current.handleChangePeriodoFinal(d('2024-01-31'))
            })
            expect(result.current.filtrosDesabilitados).toBe(false)
        })
    })

    it('retorna erro quando data é inválida', () => {
        const { result } = renderHook(() => useFiltroData())

        const dataInvalida = dayjs('invalid-date')
        act(() => {
            result.current.handleChangePeriodoInicial(dataInvalida)
        })

        expect(result.current.erroDataInicial).toBe('Data inválida')
    })
})
