import React from 'react'
import '@testing-library/jest-dom'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import CreateFolder from 'src/components/create-folder/CreateFolder'

const renderCreateFolder = (initialName = '') => {
    const handleCreateFolder = jest.fn()
    const handleTrasitionField = jest.fn()
    const setFolderNameCalls: string[] = []

    const Wrapper: React.FC = () => {
        const [name, setName] = React.useState(initialName)
        return (
            <CreateFolder
                folderName={name}
                setFolderName={value => {
                    setFolderNameCalls.push(value)
                    setName(value)
                }}
                handleCreateFolder={handleCreateFolder}
                handleTrasitionField={handleTrasitionField}
            />
        )
    }

    render(<Wrapper />)

    return {
        getInput: () => screen.getByRole('textbox'),
        getConfirmButton: () => screen.getByRole('button', { name: /confirmar/i }),
        handleCreateFolder,
        handleTrasitionField,
        setFolderNameCalls
    }
}

test('calls handlers when confirming valid folder name', async () => {
    const { getConfirmButton, handleCreateFolder, setFolderNameCalls } = renderCreateFolder('Nova pasta')

    userEvent.click(getConfirmButton())

    expect(handleCreateFolder).toHaveBeenCalledWith('Nova pasta')
    expect(setFolderNameCalls).toEqual(['Nova pasta', 'Nova pasta', 'Nova pasta'])
})

test('confirm button disables for empty or whitespace-only values and enables for valid input', async () => {
    const { getInput, getConfirmButton } = renderCreateFolder('')
    const input = getInput()
    const confirmButton = getConfirmButton()

    expect(confirmButton).toBeDisabled()

    userEvent.type(input, '   ')
    expect(confirmButton).toBeDisabled()

    userEvent.clear(input)
    userEvent.type(input, 'Folder')
    expect(confirmButton).not.toBeDisabled()
})

test('shows and clears max length warning when reaching 40 characters', async () => {
    const { getInput } = renderCreateFolder('')
    const warning = 'Máximo permitido de 40 caracteres.'

    userEvent.type(getInput(), 'A'.repeat(40))
    expect(screen.getByText(warning)).toBeInTheDocument()

    userEvent.type(getInput(), '{backspace}')
    expect(screen.queryByText(warning)).not.toBeInTheDocument()
})

test('does not submit when title contains leading or trailing spaces', async () => {
    const { getInput, getConfirmButton, handleCreateFolder, handleTrasitionField } = renderCreateFolder('')

    userEvent.type(getInput(), ' Pasta ')
    expect(getConfirmButton()).not.toBeDisabled()

    userEvent.click(getConfirmButton())

    expect(handleCreateFolder).not.toHaveBeenCalled()
    expect(handleTrasitionField).not.toHaveBeenCalled()
})
