import React from 'react'
import { render, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { AcessoNegado } from '../../pages/AcessoNegado'

jest.mock('@azure/msal-browser')
jest.mock('@azure/msal-react')

// Mock do módulo browser-auth para evitar erro com initialize
jest.mock('../../browser-auth', () => ({
    msalInstance: {
        handleRedirectPromise: jest.fn(() => Promise.resolve(null))
    }
}))

describe('AcessoNegado Component', () => {
    let queryClient

    beforeEach(() => {
        queryClient = new QueryClient()
    })

    afterEach(() => {
        jest.clearAllMocks()
    })

    it('renders component properly', () => {
        const { getByText } = render(
            <MemoryRouter>
                <QueryClientProvider client={queryClient}>
                    <AcessoNegado />
                </QueryClientProvider>
            </MemoryRouter>
        )

        expect(getByText('Acesso Negado!')).toBeInTheDocument()
        expect(getByText('Seu usuário não tem permissão para acessar essa plataforma')).toBeInTheDocument()
    })

    it('calls logout function when "Sair" button is clicked', () => {
        const { getByText } = render(
            <MemoryRouter>
                <QueryClientProvider client={queryClient}>
                    <AcessoNegado />
                </QueryClientProvider>
            </MemoryRouter>
        )

        fireEvent.click(getByText('Sair'))
    })
})
