import { fireEvent, render, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'
import CitationInner, { ICitation, ICitationProps } from '../../../components/citation-inner/CitationInner'
import { AlertProvider } from '../../../context/AlertContext' // Adjust this import based on your project structure
import { act } from 'react-dom/test-utils'

import { downloadFile } from '../../../infrastructure/api'

import * as CitationContext from 'src/context/CitationContext'

const { CitationProvider } = CitationContext

jest.mock('../../../infrastructure/api')

const citationDefaultMock: ICitation = {
    messageCodigo: 'ABCD',
    index: 1,
    isFile: true,
    trecho: { conteudo: 'A reposta sobre tudo é 42.', link_sistema: 'http://chat.test' },
    key: 'cit-ABCD-1',
    disabled: false,
    occurrenceId: 'occ-123'
}

const defaultCitationPropsMock: ICitationProps = {
    citation: citationDefaultMock
}

describe('Unit Test CitationInner', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    const renderWithProvider = (component: React.ReactNode) => {
        return render(
            <AlertProvider>
                <CitationProvider>{component} </CitationProvider>
            </AlertProvider>
        )
    }

    test('should not renderize when trecho is null', () => {
        const citation = { ...defaultCitationPropsMock.citation, trecho: null }
        const { queryByTestId } = renderWithProvider(
            <CitationInner
                {...defaultCitationPropsMock}
                citation={citation}
            />
        )
        expect(queryByTestId(`collapse-inner-${citation.key}`)).toBeNull()
    })

    test('should not renderize when disabled is true', () => {
        const citation = { ...defaultCitationPropsMock.citation, disabled: true }
        const { queryByTestId } = renderWithProvider(
            <CitationInner
                {...defaultCitationPropsMock}
                citation={citation}
            />
        )
        expect(queryByTestId(`collapse-inner-${citation.key}`)).toBeNull()
    })

    test('should renderize button Download when isFile is passed true', () => {
        const citation = { ...defaultCitationPropsMock.citation, isFile: true }
        const { queryByTestId } = renderWithProvider(
            <CitationInner
                {...defaultCitationPropsMock}
                citation={citation}
            />
        )
        expect(queryByTestId('cit-inner-btn-download-file')).toBeInTheDocument()
    })

    test('should a Content given by props renderized in a Component', () => {
        const citation = { ...defaultCitationPropsMock.citation, trecho: { conteudo: 'As jurisprudências x' } }
        const { getByText } = renderWithProvider(
            <CitationInner
                {...defaultCitationPropsMock}
                citation={citation}
            />
        )
        expect(getByText('As jurisprudências x')).toBeInTheDocument()
    })

    // test('should a link be present when props given is not File', () => {
    //     const citation = { ...defaultCitationPropsMock.citation, isFile: false }
    //     const { queryByTestId } = renderWithProvider(
    //         <CitationInner
    //             {...defaultCitationPropsMock}
    //             citation={citation}
    //         />
    //     )
    //
    //     expect(queryByTestId('trecho-link')).toBeInTheDocument()
    // })

    test('should call close() from useCitation when clicking close button (isFile)', () => {
        const closeMock = jest.fn()
        jest.spyOn(CitationContext, 'useCitation').mockReturnValue({
            isOpen: jest.fn(() => true),
            toggle: jest.fn(),
            close: closeMock
        } as any)

        const { getByTestId } = renderWithProvider(<CitationInner citation={defaultCitationPropsMock.citation} />)

        const buttonClose = getByTestId('button-upper-close')
        fireEvent.click(buttonClose)

        expect(closeMock).toHaveBeenCalledWith('ABCD', 1, 'occ-123')
    })

    test('should call close() from useCitation when clicking close button (not isFile)', () => {
        const closeMock = jest.fn()
        jest.spyOn(CitationContext, 'useCitation').mockReturnValue({
            isOpen: jest.fn(() => true),
            toggle: jest.fn(),
            close: closeMock
        } as any)

        const citation = { ...defaultCitationPropsMock.citation, isFile: false }

        const { getByTestId } = renderWithProvider(<CitationInner citation={citation} />)
        const buttonClose = getByTestId('button-upper-close')
        fireEvent.click(buttonClose)

        expect(closeMock).toHaveBeenCalledWith('ABCD', 1, 'occ-123')
    })

    // test('should copy a link to the clipboard', async () => {
    //     const writeTextMock = jest.fn().mockResolvedValue(undefined)
    //     Object.assign(navigator, { clipboard: { writeText: writeTextMock } })
    //
    //     const citation = {
    //         ...defaultCitationPropsMock.citation,
    //         isFile: false,
    //         trecho: { link_sistema: 'http://chat.test' }
    //     }
    //
    //     const { getByLabelText } = renderWithProvider(<CitationInner citation={citation} />)
    //
    //     fireEvent.click(getByLabelText('Copiar link'))
    //     await waitFor(() => {
    //         expect(writeTextMock).toHaveBeenCalledWith('http://chat.test')
    //     })
    // })

    // test('should open link in a new tab when link is clicked', () => {
    //     const citation = { ...defaultCitationPropsMock.citation, isFile: false }
    //     const { getByText } = renderWithProvider(
    //         <CitationInner
    //             {...defaultCitationPropsMock}
    //             citation={citation}
    //         />
    //     )
    //
    //     const openMock = jest.spyOn(window, 'open').mockImplementation(() => null)
    //     fireEvent.click(getByText('http://chat.test')) // Assumindo que o link é exibido como texto
    //     expect(openMock).toHaveBeenCalledWith('http://chat.test', '_blank')
    //     openMock.mockRestore()
    // })
})
