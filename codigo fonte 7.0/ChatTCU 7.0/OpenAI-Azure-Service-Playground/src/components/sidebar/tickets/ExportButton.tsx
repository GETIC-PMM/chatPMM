import { useEffect, useState } from 'react'
import { Menu, MenuItem, Typography } from '@mui/material'
import { ButtonUnio } from 'src/design-system'
import { ExportFormat } from './utils/exportGenerators'

const FORMATS: ExportFormat[] = ['CSV', 'PDF', 'XLSX', 'DOCX']

interface ExportButtonProps {
    count: number
    disabled: boolean
    onExport: (format: ExportFormat) => void
}

const ExportButton: React.FC<ExportButtonProps> = ({ count, disabled, onExport }) => {
    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
    const [selectedFormat, setSelectedFormat] = useState<ExportFormat | null>(null)

    useEffect(() => {
        if (disabled) setSelectedFormat(null)
    }, [disabled])

    const handleClick = (e: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(e.currentTarget)
    }

    const handleSelectFormat = (format: ExportFormat) => {
        setSelectedFormat(format)
        setAnchorEl(null)
        onExport(format)
    }

    const label = selectedFormat ? `Exportar dados (${count}) ${selectedFormat}` : 'Exportar dados'

    return (
        <>
            <ButtonUnio
                variant='outlined'
                size='medium'
                disabled={disabled}
                onClick={handleClick}
                startIcon={
                    <span
                        className='icon-upload'
                        style={{ fontSize: '14px' }}
                    />
                }
                endIcon={
                    <span
                        className='icon-chevron-down'
                        style={{ fontSize: '14px' }}
                    />
                }>
                {label}
            </ButtonUnio>

            <Menu
                anchorEl={anchorEl}
                open={Boolean(anchorEl)}
                onClose={() => setAnchorEl(null)}
                anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
                transformOrigin={{ vertical: 'top', horizontal: 'right' }}>
                {FORMATS.map(format => (
                    <MenuItem
                        key={format}
                        selected={format === selectedFormat}
                        onClick={() => handleSelectFormat(format)}
                        sx={{ minWidth: 120 }}>
                        <Typography variant='body2'>{format}</Typography>
                    </MenuItem>
                ))}
            </Menu>
        </>
    )
}

export default ExportButton
