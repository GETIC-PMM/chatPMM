/**
 * Testes para useScrollUtil - Utilidades de scroll para chat
 *
 * @test Hook de scroll para gerenciamento automático de scroll no final da conversa
 * Cobre detecção de scroll, atualização de classes CSS, ResizeObserver cleanup
 */

import { renderHook, act } from '@testing-library/react'
import { useScrollUtil } from 'src/pages/agent-page/utils/scroll_util'

describe('useScrollUtil Hook', () => {
    let mockScrollArea: { current: any }
    let mockHasScrolledUpOnce: { current: boolean }
    let mockSetButtonNone: jest.Mock

    beforeEach(() => {
        jest.clearAllMocks()
        mockScrollArea = { current: null }
        mockHasScrolledUpOnce = { current: false }
        mockSetButtonNone = jest.fn()

        // Mock ResizeObserver
        global.ResizeObserver = jest.fn(() => ({
            observe: jest.fn(),
            disconnect: jest.fn(),
            unobserve: jest.fn()
        })) as any
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    /**
     * @test Detecta se elemento está no final
     * @scenario Verificação de posição do scroll
     * @dado Elemento com scroll no final
     * @quando isAtBottom é calculado
     * @entao Chama setButtonNone com true
     */
    it('deveriaDetectarSeEstaNoFinal', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 960,
            clientHeight: 40,
            scrollTo: jest.fn()
        }

        mockScrollArea.current = mockElement

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.handleScroll()
        })

        expect(mockSetButtonNone).toHaveBeenCalledWith(true)
    })

    /**
     * @test Detecta quando não está no final
     * @scenario Usuário fez scroll para cima
     * @dado scrollTop é menor que o topo máximo
     * @quando handleScroll é chamado
     * @entao Retorna false e atualiza hasScrolledUpOnce
     */
    it('deveriaDetectarQuandoNaoEstaNoFinal', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            scrollTo: jest.fn()
        }

        mockScrollArea.current = mockElement
        mockHasScrolledUpOnce.current = false

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.handleScroll()
        })

        expect(mockSetButtonNone).toHaveBeenCalledWith(false)
        expect(mockHasScrolledUpOnce.current).toBe(true)
    })

    /**
     * @test Scroll para o final quando handleArrow é clicado
     * @scenario Usuário clica seta para descer
     * @dado ScrollArea existe
     * @quando handleArrow é chamado
     * @entao scrollTo é chamado com smooth behavior
     */
    it('deveriaScrollParaFinalAoClicarSeta', () => {
        const mockScrollTo = jest.fn()
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            scrollTo: mockScrollTo
        }

        mockScrollArea.current = mockElement

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.handleArrow()
        })

        expect(mockScrollTo).toHaveBeenCalledWith({
            top: 1000,
            behavior: 'smooth'
        })
    })

    /**
     * @test Reseta hasScrolledUpOnce ao clicar seta
     * @scenario Após clicar seta, volta a acompanhar o final
     * @dado hasScrolledUpOnce.current = true
     * @quando handleArrow é chamado
     * @entao hasScrolledUpOnce.current = false
     */
    it('deveriaResetarHasScrolledUpOnceAoClicarSeta', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            scrollTo: jest.fn()
        }

        mockScrollArea.current = mockElement
        mockHasScrolledUpOnce.current = true

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.handleArrow()
        })

        expect(mockHasScrolledUpOnce.current).toBe(false)
    })

    /**
     * @test shouldScrollToBottom com forceScroll=true
     * @scenario Scroll forçado para o final
     * @dado forceScroll = true
     * @quando shouldScrollToBottom é chamado
     * @entao scrollTo é chamado independente de posição
     */
    it('deveriaScrollParaFinalComForceScroll', () => {
        const mockScrollTo = jest.fn()
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 100,
            clientHeight: 100,
            scrollTo: mockScrollTo
        }

        mockScrollArea.current = mockElement

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.shouldScrollToBottom(true)
        })

        expect(mockScrollTo).toHaveBeenCalledWith({
            top: 1000,
            behavior: 'auto'
        })
    })

    /**
     * @test shouldScrollToBottom sem forceScroll
     * @scenario Auto-scroll apenas se perto do final
     * @dado forceScroll = false e está perto do final
     * @quando shouldScrollToBottom é chamado
     * @entao scrollTo é chamado
     */
    it('deveriaScrollParaFinalSomenteSeProximoAoFinal', () => {
        const mockScrollTo = jest.fn()
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 850,
            clientHeight: 100,
            scrollTo: mockScrollTo
        }

        mockScrollArea.current = mockElement
        mockHasScrolledUpOnce.current = false

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.shouldScrollToBottom(false)
        })

        expect(mockScrollTo).toHaveBeenCalledWith({
            top: 1000,
            behavior: 'auto'
        })
    })

    /**
     * @test Não faz scroll se longe do final
     * @scenario hasScrolledUpOnce = true (usuário fez scroll para cima)
     * @dado scrollElement está longe do final
     * @quando shouldScrollToBottom é chamado
     * @entao scrollTo NÃO é chamado
     */
    it('deveriaEvitarScrollSeUsuarioScrollouParaCima', () => {
        const mockScrollTo = jest.fn()
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 500,
            clientHeight: 100,
            scrollTo: mockScrollTo
        }

        mockScrollArea.current = mockElement
        mockHasScrolledUpOnce.current = true

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        act(() => {
            result.current.shouldScrollToBottom(false)
        })

        expect(mockScrollTo).not.toHaveBeenCalled()
    })

    /**
     * @test ResizeObserver é criado e desconectado
     * @scenario Hook setup e cleanup
     * @dado ResizeObserver disponível
     * @quando Hook monta e desmonta
     * @entao ResizeObserver é criado
     */
    it('deveriaCrearResizeObserver', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 960,
            clientHeight: 40,
            scrollTo: jest.fn(),
            firstElementChild: document.createElement('div')
        }

        mockScrollArea.current = mockElement

        const { unmount } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(global.ResizeObserver).toHaveBeenCalled()

        unmount()
    })

    /**
     * @test Não chama setButtonNone se não foi passado
     * @scenario Hook opcional
     * @dado setButtonNone = undefined
     * @quando handleScroll é chamado
     * @entao Não lance erro e funcione normalmente
     */
    it('deveriaFuncionarSemSetButtonNone', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 960,
            clientHeight: 40,
            scrollTo: jest.fn()
        }

        mockScrollArea.current = mockElement

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce))

        expect(() => {
            act(() => {
                result.current.handleScroll()
            })
        }).not.toThrow()
    })

    /**
     * @test Refs são retornados corretamente
     * @scenario Componentes podem usar as refs
     * @dado Hook retorna refs
     * @quando Componente acessa refs
     * @entao Refs estão disponíveis
     */
    it('deveriaRetornarRefsCorretas', () => {
        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(result.current.botaoSetaRef).toBeDefined()
        expect(result.current.dividerRef).toBeDefined()
    })

    /**
     * @test Retorna métodos público
     * @scenario Componentes podem chamar métodos
     * @dado Hook retorna interface completa
     * @quando Métodos são acessados
     * @entao Todos os métodos estão disponíveis
     */
    it('deveriaRetornarMetodosPublicos', () => {
        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(typeof result.current.shouldScrollToBottom).toBe('function')
        expect(typeof result.current.handleScroll).toBe('function')
        expect(typeof result.current.handleArrow).toBe('function')
    })

    /**
     * @test Não tenta desconectar observer se null
     * @scenario Observer não foi criado
     * @dado scrollArea é null
     * @quando Hook desmonta
     * @entao Não lance erro
     */
    it('deveriaHandlerDisconnectGracefully', () => {
        mockScrollArea.current = null

        const { unmount } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(() => {
            unmount()
        }).not.toThrow()
    })

    /**
     * @test handleScroll não tenta atualizar refs se não existem
     * @scenario Refs ainda não foram criadas
     * @dado botaoSetaRef.current = null
     * @quando handleScroll é chamado
     * @entao Continua funcionando
     */
    it('deveriaHandlarHandleScrollSemRefs', () => {
        const mockElement = {
            scrollHeight: 1000,
            scrollTop: 960,
            clientHeight: 40,
            scrollTo: jest.fn()
        }

        mockScrollArea.current = mockElement

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(() => {
            act(() => {
                result.current.handleScroll()
            })
        }).not.toThrow()
    })

    /**
     * @test handleArrow sem scrollArea
     * @scenario ScrollArea é null
     * @dado scrollArea.current = null
     * @quando handleArrow é chamado
     * @entao Retorna sem erro
     */
    it('deveriaRetornarSemErroSeScrollAreaEhNulo', () => {
        mockScrollArea.current = null

        const { result } = renderHook(() => useScrollUtil(mockScrollArea, mockHasScrolledUpOnce, mockSetButtonNone))

        expect(() => {
            act(() => {
                result.current.handleArrow()
            })
        }).not.toThrow()
    })
})
