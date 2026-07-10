import React, { useState } from 'react'
import { FormControlUnio } from 'src/design-system'
import { v4 as uuidv4 } from 'uuid'

import { Box, Select, MenuItem, SelectChangeEvent } from '@mui/material'

type SelectFolderProps = {
    folders: any[]
    opcaoSelecionada: string
    setOpcaoSelecionada: React.Dispatch<React.SetStateAction<string>>
    handleFolderField: () => void
}

const SelectChevronIcon: React.FC<{ className?: string }> = ({ className }) => {
    const isOpen = className?.includes('MuiSelect-iconOpen') ?? false
    return (
        <Box style={{ cursor: 'pointer', marginRight: '8px' }}>
            {isOpen ? (
                <span className='icon-chevron-up custom-chevron' />
            ) : (
                <span className='icon-chevron-down custom-chevron' />
            )}
        </Box>
    )
}

const SelectDir: React.FC<SelectFolderProps> = ({
    folders,
    opcaoSelecionada,
    setOpcaoSelecionada,
    handleFolderField
}) => {
    const [open, setOpen] = useState(false)

    const handleSelecaoChange = (event: SelectChangeEvent<string>) => {
        setOpcaoSelecionada(event.target.value)
    }

    return (
        <Box className='select-folder'>
            <FormControlUnio
                fullWidth
                size='medium'>
                <Select
                    className={'select-folder__select'}
                    value={opcaoSelecionada}
                    onChange={handleSelecaoChange}
                    displayEmpty
                    open={open}
                    onClose={() => setOpen(false)}
                    onOpen={() => setOpen(true)}
                    inputProps={{ 'aria-label': 'Without label' }}
                    IconComponent={SelectChevronIcon}>
                    {folders.map(folder => (
                        <MenuItem
                            className='select-folder__item'
                            key={`select-${uuidv4()}`}
                            value={folder.id}>
                            {folder.nome}
                        </MenuItem>
                    ))}
                </Select>
            </FormControlUnio>
        </Box>
    )
}

export default SelectDir
