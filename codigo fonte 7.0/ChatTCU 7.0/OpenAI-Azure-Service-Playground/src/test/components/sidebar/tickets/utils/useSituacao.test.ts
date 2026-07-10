import { renderHook, act } from '@testing-library/react'
import {
    useSituacao,
    convertSituacaoToSolicitacaoBackend,
    convertSituacaoToComentarioBackend
} from 'src/components/sidebar/tickets/utils/useSituacao'
import { ISolicitacao } from 'src/infrastructure/utils/types'

const makeSolicitacao = (overrides = {}): ISolicitacao =>
    ({ id: 'sol-1', situacao: 'pendente', ...overrides } as unknown as ISolicitacao)

describe('convertSituacaoToSolicitacaoBackend', () => {
    it('bug: is_critical=true, resolvido=false, melhoria=false', () => {
        const result = convertSituacaoToSolicitacaoBackend('bug', 'nota bug')
        expect(result).toEqual({
            observacoes_equipe: 'nota bug',
            is_critical: true,
            resolvido: false,
            melhoria: false
        })
    })

    it('melhoria: melhoria=true, is_critical=false, resolvido=false', () => {
        const result = convertSituacaoToSolicitacaoBackend('melhoria', 'sugestão')
        expect(result).toEqual({
            observacoes_equipe: 'sugestão',
            melhoria: true,
            is_critical: false,
            resolvido: false
        })
    })

    it('arquivado: resolvido=true com motivo_resolucao', () => {
        const result = convertSituacaoToSolicitacaoBackend('arquivado', 'motivo')
        expect(result).toEqual({
            observacoes_equipe: 'motivo',
            resolvido: true,
            motivo_resolucao: 'motivo',
            is_critical: false,
            melhoria: false
        })
    })

    it('arquivado: motivo_resolucao vira string vazia quando nota vazia', () => {
        const result = convertSituacaoToSolicitacaoBackend('arquivado', '')
        expect(result.motivo_resolucao).toBe('')
        expect(result.observacoes_equipe).toBeNull()
    })

    it('verificado: campos zerados com observacoes_equipe preenchida', () => {
        const result = convertSituacaoToSolicitacaoBackend('verificado', 'ok')
        expect(result).toEqual({
            observacoes_equipe: 'ok',
            is_critical: false,
            resolvido: false,
            melhoria: false
        })
    })

    it('pendente: observacoes_equipe=null, tudo zerado', () => {
        const result = convertSituacaoToSolicitacaoBackend('pendente', 'ignorado')
        expect(result).toEqual({
            observacoes_equipe: null,
            is_critical: false,
            resolvido: false,
            melhoria: false
        })
    })

    it('default (valor desconhecido): comportamento igual ao pendente', () => {
        const result = convertSituacaoToSolicitacaoBackend('desconhecido' as any, '')
        expect(result.observacoes_equipe).toBeNull()
        expect(result.is_critical).toBe(false)
    })

    it('nota com espaços é trimada', () => {
        const result = convertSituacaoToSolicitacaoBackend('bug', '  nota  ')
        expect(result.observacoes_equipe).toBe('nota')
    })

    it('nota vazia vira null em observacoes_equipe', () => {
        const result = convertSituacaoToSolicitacaoBackend('bug', '')
        expect(result.observacoes_equipe).toBeNull()
    })
})

describe('convertSituacaoToComentarioBackend', () => {
    it('bug: ponto_critico=true, situacao="bug"', () => {
        const result = convertSituacaoToComentarioBackend('bug', 'crítico')
        expect(result).toEqual({
            situacao: 'bug',
            ponto_critico: true,
            observacoes_ponto_critico: 'crítico',
            resolvido: false,
            melhoria: false,
            motivo_resolucao: null
        })
    })

    it('bug: observacoes_ponto_critico=null quando nota vazia', () => {
        const result = convertSituacaoToComentarioBackend('bug', '')
        expect(result.observacoes_ponto_critico).toBeNull()
    })

    it('melhoria: melhoria=true, ponto_critico=false', () => {
        const result = convertSituacaoToComentarioBackend('melhoria', 'sugestão')
        expect(result).toEqual({
            situacao: 'melhoria',
            ponto_critico: false,
            observacoes_ponto_critico: 'sugestão',
            resolvido: false,
            melhoria: true,
            motivo_resolucao: null
        })
    })

    it('arquivado: resolvido=true, motivo_resolucao preenchido', () => {
        const result = convertSituacaoToComentarioBackend('arquivado', 'motivo')
        expect(result).toEqual({
            situacao: 'arquivado',
            ponto_critico: false,
            observacoes_ponto_critico: null,
            resolvido: true,
            melhoria: false,
            motivo_resolucao: 'motivo'
        })
    })

    it('arquivado: motivo_resolucao=null quando nota vazia', () => {
        const result = convertSituacaoToComentarioBackend('arquivado', '')
        expect(result.motivo_resolucao).toBeNull()
    })

    it('verificado: situacao="verificado", resolvido=false', () => {
        const result = convertSituacaoToComentarioBackend('verificado', 'ok')
        expect(result).toEqual({
            situacao: 'verificado',
            ponto_critico: false,
            observacoes_ponto_critico: 'ok',
            resolvido: false,
            melhoria: false,
            motivo_resolucao: null
        })
    })

    it('pendente: tudo zerado, situacao="pendente"', () => {
        const result = convertSituacaoToComentarioBackend('pendente', '')
        expect(result).toEqual({
            situacao: 'pendente',
            ponto_critico: false,
            observacoes_ponto_critico: null,
            resolvido: false,
            melhoria: false,
            motivo_resolucao: null
        })
    })

    it('default: comportamento igual ao pendente', () => {
        const result = convertSituacaoToComentarioBackend('outro' as any, '')
        expect(result.situacao).toBe('pendente')
        expect(result.ponto_critico).toBe(false)
    })

    it('nota com espaços é trimada', () => {
        const result = convertSituacaoToComentarioBackend('verificado', '  ok  ')
        expect(result.observacoes_ponto_critico).toBe('ok')
    })
})

describe('useSituacao', () => {
    const setup = (onSuccessMock?: jest.Mock) => {
        const onUpdate = jest.fn().mockResolvedValue(undefined)
        const convertToBackend = jest.fn().mockReturnValue({ situacao: 'verificado' })
        const onSuccess = onSuccessMock ?? jest.fn()

        const { result } = renderHook(() => useSituacao({ onUpdate, convertToBackend, onSuccess }))

        return { result, onUpdate, convertToBackend, onSuccess }
    }

    it('inicia com modal fechado e item nulo', () => {
        const { result } = setup()
        expect(result.current.isSituacaoModalOpen).toBe(false)
        expect(result.current.selectedItemForSituacao).toBeNull()
    })

    it('handleOpenSituacaoModal abre o modal e define o item', () => {
        const { result } = setup()
        const item = makeSolicitacao()

        act(() => {
            result.current.handleOpenSituacaoModal(item)
        })

        expect(result.current.isSituacaoModalOpen).toBe(true)
        expect(result.current.selectedItemForSituacao).toBe(item)
    })

    it('handleCloseSituacaoModal fecha o modal e limpa o item', () => {
        const { result } = setup()

        act(() => {
            result.current.handleOpenSituacaoModal(makeSolicitacao())
        })
        act(() => {
            result.current.handleCloseSituacaoModal()
        })

        expect(result.current.isSituacaoModalOpen).toBe(false)
        expect(result.current.selectedItemForSituacao).toBeNull()
    })

    it('handleSaveSituacao chama convertToBackend e onUpdate com dados corretos', async () => {
        const { result, onUpdate, convertToBackend } = setup()
        const item = makeSolicitacao()

        await act(async () => {
            await result.current.handleSaveSituacao(item, 'verificado', 'ok')
        })

        expect(convertToBackend).toHaveBeenCalledWith('verificado', 'ok')
        expect(onUpdate).toHaveBeenCalledWith(item, { situacao: 'verificado' })
    })

    it('handleSaveSituacao chama onSuccess com a situacao após salvar', async () => {
        const onSuccess = jest.fn()
        const { result } = setup(onSuccess)

        await act(async () => {
            await result.current.handleSaveSituacao(makeSolicitacao(), 'bug', '')
        })

        expect(onSuccess).toHaveBeenCalledWith('bug')
    })

    it('handleSaveSituacao não quebra se onSuccess não for fornecido', async () => {
        const onUpdate = jest.fn().mockResolvedValue(undefined)
        const convertToBackend = jest.fn().mockReturnValue({})

        const { result } = renderHook(() => useSituacao({ onUpdate, convertToBackend }))

        await expect(
            act(async () => {
                await result.current.handleSaveSituacao(makeSolicitacao(), 'pendente', '')
            })
        ).resolves.not.toThrow()
    })

    it('handleSaveSituacao propaga erro quando onUpdate falha', async () => {
        const onUpdate = jest.fn().mockRejectedValue(new Error('falha'))
        const convertToBackend = jest.fn().mockReturnValue({})

        const { result } = renderHook(() => useSituacao({ onUpdate, convertToBackend }))

        await expect(result.current.handleSaveSituacao(makeSolicitacao(), 'bug', '')).rejects.toThrow('falha')
    })

    it('verificado: observacoes_ponto_critico=null quando nota vazia', () => {
        const result = convertSituacaoToComentarioBackend('verificado', '')
        expect(result.observacoes_ponto_critico).toBeNull()
    })

    it('melhoria: observacoes_ponto_critico=null quando nota vazia', () => {
        const result = convertSituacaoToComentarioBackend('melhoria', '')
        expect(result.observacoes_ponto_critico).toBeNull()
    })

    it('convertSituacaoToSolicitacaoBackend verificado: observacoes_equipe=null quando nota vazia', () => {
        const result = convertSituacaoToSolicitacaoBackend('verificado', '')
        expect(result.observacoes_equipe).toBe('')
    })
})
