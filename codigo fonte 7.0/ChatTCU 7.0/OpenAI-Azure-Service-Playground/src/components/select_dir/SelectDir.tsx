import {
    Box,
    FormControl,
    IconButton,
    Tooltip,
    Select,
    MenuItem,
    InputAdornment,
    SelectChangeEvent
} from '@mui/material'
import React, { useCallback, useState } from 'react'
import { v4 as uuidv4 } from 'uuid'

import { formatMessage } from 'src/locales/intlHelper'

type SelectDirProps = {
    folders: any[]
    opcaoSelecionada: string
    setOpcaoSelecionada: React.Dispatch<React.SetStateAction<string>>
    handleFolderField: () => void
}

const ChevronIcon: React.FC<{ open: boolean; onClick: () => void }> = ({ open, onClick }) => (
    <Box
        onClick={onClick}
        style={{ cursor: 'pointer' }}>
        {open ? <span className='icon-chevron-up' /> : <span className='icon-chevron-down' />}
    </Box>
)

const SelectDir: React.FC<SelectDirProps> = ({ folders, opcaoSelecionada, setOpcaoSelecionada, handleFolderField }) => {
    const [open, setOpen] = useState(false)

    const handleSelecaoChange = (event: SelectChangeEvent<string>) => {
        setOpcaoSelecionada(event.target.value)
    }

    // eslint-disable-next-line react-hooks/exhaustive-deps
    const toggleOpen = () => {
        setOpen(!open)
    }

    const SelectIconComponent = useCallback(
        () => (
            <ChevronIcon
                open={open}
                onClick={toggleOpen}
            />
        ),
        [open, toggleOpen]
    )

    return (
        <Box
            display='flex'
            alignItems='center'>
            <FormControl fullWidth>
                <Select
                    className={'select-dir-new'}
                    value={opcaoSelecionada}
                    onChange={handleSelecaoChange}
                    displayEmpty
                    size='small'
                    open={open}
                    onClose={() => setOpen(false)}
                    onOpen={() => setOpen(true)}
                    inputProps={{ 'aria-label': 'Without label' }}
                    IconComponent={SelectIconComponent}
                    style={{ fontSize: '.8rem' }}
                    endAdornment={
                        <InputAdornment position='end'>
                            <Box
                                sx={{
                                    borderLeft: '1px solid #ccc',
                                    height: '40px',
                                    marginRight: '2px'
                                }}
                            />

                            <Tooltip
                                title={formatMessage('label.novaPasta')}
                                arrow>
                                <IconButton
                                    aria-label={formatMessage('label.novaPasta')}
                                    data-testid='save-folder'
                                    onClick={handleFolderField}>
                                    <span className='icon-folder-plus' />
                                </IconButton>
                            </Tooltip>
                        </InputAdornment>
                    }>
                    {folders.map(folder => (
                        <MenuItem
                            className='ola select-dir-item'
                            key={`select-${uuidv4()}`}
                            value={folder.id}
                            style={{ fontSize: '.8rem' }}>
                            {folder.nome}
                        </MenuItem>
                    ))}
                </Select>
            </FormControl>
        </Box>
    )
}

export default SelectDir
