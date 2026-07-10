import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { MemoryRouter } from 'react-router-dom'
import ListFoldersCustom from '../../../components/sidebar/list-folders-custom/ListFoldersCustom'

jest.mock('src/design-system', () => {
    const CheckboxUnio = ({ onChange, checked, disabled, ...rest }: any) =>
        React.createElement('input', {
            type: 'checkbox',
            defaultChecked: checked,
            disabled,
            onChange,
            ...rest
        })
    return { CheckboxUnio }
})

jest.mock('../../../components/operator/if', () => {
    return {
        __esModule: true,
        default: ({ test, children }: any) => (test ? React.createElement(React.Fragment, null, children) : null)
    }
})

jest.mock('../../../components/global-files-actions-menu/GlobalFilesActionsMenu', () => {
    return {
        __esModule: true,
        default: () => React.createElement('div', { 'data-testid': 'global-files-actions-menu' })
    }
})

jest.mock('../../../components/folder-actions-menu/FolderActionsMenu', () => {
    return {
        __esModule: true,
        default: (props: any) =>
            React.createElement('div', { 'data-testid': props['data-testid'] ?? 'folder-action-menu' })
    }
})

jest.mock('../../../components/file-actions-menu/FileActionsMenu', () => {
    return {
        __esModule: true,
        default: (props: any) =>
            React.createElement('div', { 'data-testid': props['data-testid'] ?? 'file-action-menu' })
    }
})

jest.mock('../../../components/circularprogress-with-label/CircularProgressWithLabel', () => {
    return {
        __esModule: true,
        CircularProgressWithLabel: (props: any) =>
            React.createElement('div', { 'data-testid': props['data-testid'] ?? 'progressbar' })
    }
})

jest.mock('../../../utils/enum/MidiasAceitasEnum', () => ({
    getMidiaByExtensao: jest.fn(() => ({ icon: 'mock-icon' }))
}))

jest.mock('../../../components/sidebar/list-folders-custom/ListFoldersCustom.scss', () => ({}))

const createFile = (overrides: Record<string, unknown> = {}) =>
    ({
        id: 'file-1',
        nome: 'File 1',
        status: 'PRONTO',
        selected: false,
        show: true,
        uploaded: true,
        tipo_midia: 'pdf',
        id_pasta_pai: 'folder-1',
        ...overrides
    } as any)

const createFolder = (overrides: Record<string, unknown> = {}) =>
    ({
        id: 'folder-1',
        nome: 'Folder 1',
        arquivos: [createFile()],
        open: true,
        show: true,
        selected: false,
        ...overrides
    } as any)

type ComponentProps = React.ComponentProps<typeof ListFoldersCustom>

const renderComponent = (overrideProps: Partial<ComponentProps> = {}, initialEntries: string[] = ['/']) => {
    const props: ComponentProps = {
        filteredFolder: [createFolder()],
        onSelectFolder: jest.fn(),
        handleDeleteFolder: jest.fn(),
        handleEditFolder: jest.fn().mockResolvedValue(true),
        handleDownloadFolder: jest.fn().mockResolvedValue(undefined),
        handleDeleteFiles: jest.fn(),
        handleMovedFileBulk: jest.fn(),
        handleEditFile: jest.fn().mockResolvedValue(true),
        handleDeleteFile: jest.fn(),
        handleDownloadFile: jest.fn().mockResolvedValue(undefined),
        handleMovedFile: jest.fn(),
        onSelectFile: jest.fn(),
        profile: undefined,
        filesSelected: [],
        handleDeleteFilesFromDifferentFolders: jest.fn(),
        handleMoveFilesFromDifferentFolders: jest.fn(),
        ...overrideProps
    }
    return {
        props,
        ...render(
            <MemoryRouter initialEntries={initialEntries}>
                <ListFoldersCustom {...props} />
            </MemoryRouter>
        )
    }
}

describe('ListFoldersCustom', () => {
    it('renders folder contents and toggles collapse state manually', async () => {
        const { props } = renderComponent()
        expect(screen.getByText('Folder 1')).toBeInTheDocument()
        expect(screen.getByTestId('file-name-file-1')).toHaveTextContent('File 1')

        fireEvent.click(screen.getAllByRole('checkbox')[0])
        expect(props.onSelectFolder).toHaveBeenCalledWith(expect.objectContaining({ id: 'folder-1' }))

        fireEvent.click(screen.getByTestId('down'))
        await waitFor(() => expect(screen.queryByTestId('file-name-file-1')).not.toBeInTheDocument())

        fireEvent.click(screen.getByTestId('icon-chevron-right-folder-1'))
        expect(await screen.findByTestId('file-name-file-1')).toBeInTheDocument()
    })

    it('renders global actions menu when multiple files are selected', () => {
        renderComponent({
            filesSelected: [
                { folderId: 'folder-1', fileId: 'file-1' },
                { folderId: 'folder-2', fileId: 'file-2' }
            ] as any
        })
        expect(screen.getByTestId('global-files-actions-menu')).toBeInTheDocument()
    })

    it('disables folder and file interactions for Gabi agent context', () => {
        renderComponent({}, ['/workspace/gabi?tab=files'])
        const folderCheckbox = screen.getAllByRole('checkbox')[0] as HTMLInputElement
        const fileCheckbox = screen.getByRole('checkbox', { name: 'file-file-1' }) as HTMLInputElement

        expect(folderCheckbox).toBeDisabled()
        expect(fileCheckbox).toBeDisabled()
        expect(screen.queryByTestId('folder-action-menu')).not.toBeInTheDocument()
        expect(screen.queryByTestId('file-action-menu')).not.toBeInTheDocument()
    })

    it('calls onSelectFile with folder and checked state for ready files', () => {
        const { props } = renderComponent()
        fireEvent.click(screen.getByRole('checkbox', { name: 'file-file-1' }))
        expect(props.onSelectFile).toHaveBeenCalledWith(expect.objectContaining({ id: 'folder-1' }), 'file-1', true)
    })

    it('shows upload progress while file is not uploaded', () => {
        renderComponent({
            filteredFolder: [createFolder({ arquivos: [createFile({ id: 'file-2', uploaded: false })] })] as any
        })
        expect(screen.getByTestId('progressbar')).toBeInTheDocument()
    })
})
