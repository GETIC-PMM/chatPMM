import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { LinkPreviewCard } from 'src/components/chat-box/message/components/link-preview-card/LinkPreviewCard'

type ObserverInstance = {
    callback: IntersectionObserverCallback
    observe: jest.Mock
    disconnect: jest.Mock
    unobserve: jest.Mock
}

const observerInstances: ObserverInstance[] = []

class IntersectionObserverMock {
    callback: IntersectionObserverCallback
    observe: jest.Mock
    disconnect: jest.Mock
    unobserve: jest.Mock

    constructor(callback: IntersectionObserverCallback) {
        this.callback = callback
        this.observe = jest.fn()
        this.disconnect = jest.fn()
        this.unobserve = jest.fn()

        observerInstances.push({
            callback: this.callback,
            observe: this.observe,
            disconnect: this.disconnect,
            unobserve: this.unobserve
        })
    }
}

const triggerIntersection = (isIntersecting: boolean) => {
    observerInstances.forEach(instance => {
        instance.callback([{ isIntersecting } as IntersectionObserverEntry], {} as IntersectionObserver)
    })
}

describe('LinkPreviewCard', () => {
    const originalIntersectionObserver = globalThis.IntersectionObserver
    const originalFetch = globalThis.fetch
    const originalOpen = window.open
    const globalAny = globalThis as any

    beforeEach(() => {
        jest.clearAllMocks()
        observerInstances.length = 0
        sessionStorage.clear()
        globalAny.IntersectionObserver = IntersectionObserverMock as any
        globalAny.fetch = jest.fn()
        window.open = jest.fn()
    })

    afterAll(() => {
        globalAny.IntersectionObserver = originalIntersectionObserver
        globalAny.fetch = originalFetch
        window.open = originalOpen
    })

    it('renderiza skeleton inicial com domínio e não busca antes de intersectar', () => {
        render(<LinkPreviewCard url='https://example.com/page' />)

        expect(screen.getByText('example.com')).toBeInTheDocument()
        expect(globalThis.fetch).not.toHaveBeenCalled()
        expect(observerInstances.length).toBe(1)
        expect(observerInstances[0].observe).toHaveBeenCalledTimes(1)
    })

    it('busca preview quando o card entra na viewport e renderiza dados de sucesso', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({
            ok: true,
            json: async () => ({
                status: 'success',
                data: {
                    title: 'Título da página',
                    description: 'Descrição resumida',
                    image: { url: 'https://cdn.example.com/capa.png' }
                }
            })
        })

        render(<LinkPreviewCard url='https://example.com/article' />)

        triggerIntersection(true)

        await waitFor(() => {
            expect(globalThis.fetch).toHaveBeenCalledWith(
                'https://api.microlink.io?url=https%3A%2F%2Fexample.com%2Farticle',
                expect.objectContaining({ signal: expect.any(AbortSignal) })
            )
        })

        expect(await screen.findByText('Título da página')).toBeInTheDocument()
        expect(screen.getByText('Descrição resumida')).toBeInTheDocument()
        expect(screen.getByText('example.com')).toBeInTheDocument()

        const previewImage = screen.getByAltText('Título da página')
        expect(previewImage).toHaveAttribute('src', 'https://cdn.example.com/capa.png')
    })

    it('abre link em nova aba ao clicar no card', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({
            ok: true,
            json: async () => ({
                status: 'success',
                data: {
                    title: 'Página clicável',
                    description: 'Teste click'
                }
            })
        })

        render(<LinkPreviewCard url='https://example.com/click' />)
        triggerIntersection(true)

        const titleNode = await screen.findByText('Página clicável')
        fireEvent.click(titleNode)

        expect(window.open).toHaveBeenCalledWith('https://example.com/click', '_blank', 'noopener,noreferrer')
    })

    it('usa fallback com título=url quando resposta HTTP falha', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({ ok: false, status: 500 })

        render(<LinkPreviewCard url='https://fail.example.com/path' />)
        triggerIntersection(true)

        expect(await screen.findByText('https://fail.example.com/path')).toBeInTheDocument()
        expect(screen.getByText('fail.example.com')).toBeInTheDocument()
    })

    it('usa fallback quando microlink não retorna status success', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({
            ok: true,
            json: async () => ({ status: 'error', data: null })
        })

        render(<LinkPreviewCard url='https://bad-api.example.com' />)
        triggerIntersection(true)

        expect(await screen.findByText('https://bad-api.example.com')).toBeInTheDocument()
        expect(screen.getByText('bad-api.example.com')).toBeInTheDocument()
    })

    it('troca para fallback de favicon quando imagem principal falha', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({
            ok: true,
            json: async () => ({
                status: 'success',
                data: {
                    title: 'Com imagem',
                    image: { url: 'https://img.example.com/hero.png' }
                }
            })
        })

        render(<LinkPreviewCard url='https://img.example.com/page' />)
        triggerIntersection(true)

        const image = await screen.findByAltText('Com imagem')
        fireEvent.error(image)

        await waitFor(() => {
            expect(screen.queryByAltText('Com imagem')).not.toBeInTheDocument()
        })
    })

    it('mostra ícone fallback quando favicon falha durante loading', () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockImplementation(() => new Promise(() => {}))

        render(<LinkPreviewCard url='https://favicon-error.example.com' />)

        const faviconImg = document.querySelector('img[src*="google.com/s2/favicons?domain=favicon-error.example.com"]')
        expect(faviconImg).toBeInTheDocument()
        if (!faviconImg) throw new Error('favicon image not found')
        fireEvent.error(faviconImg)

        expect(screen.getByText('🔗')).toBeInTheDocument()
    })

    it('carrega direto do sessionStorage sem chamar fetch', () => {
        const url = 'https://cached.example.com/doc'
        sessionStorage.setItem(
            `lpc:${url}`,
            JSON.stringify({
                url,
                title: 'Título em cache',
                description: 'Descrição em cache',
                domain: 'cached.example.com'
            })
        )

        render(<LinkPreviewCard url={url} />)

        expect(screen.getByText('Título em cache')).toBeInTheDocument()
        expect(screen.getByText('Descrição em cache')).toBeInTheDocument()
        expect(globalThis.fetch).not.toHaveBeenCalled()
    })

    it('grava no cache e evita nova busca ao remontar com a mesma url', async () => {
        const url = 'https://write-cache.example.com/page'

        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({
            ok: true,
            json: async () => ({
                status: 'success',
                data: {
                    title: 'Título persistido',
                    description: 'Descrição persistida'
                }
            })
        })

        const first = render(<LinkPreviewCard url={url} />)
        triggerIntersection(true)

        expect(await screen.findByText('Título persistido')).toBeInTheDocument()
        expect(sessionStorage.getItem(`lpc:${url}`)).toContain('Título persistido')
        expect(globalThis.fetch).toHaveBeenCalledTimes(1)

        first.unmount()

        render(<LinkPreviewCard url={url} />)

        expect(screen.getByText('Título persistido')).toBeInTheDocument()
        expect(globalThis.fetch).toHaveBeenCalledTimes(1)
    })
})
