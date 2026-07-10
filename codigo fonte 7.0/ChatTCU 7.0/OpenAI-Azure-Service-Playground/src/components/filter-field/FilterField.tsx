import React, { ChangeEvent } from 'react'
import { FormControlUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { IconButton, InputAdornment, OutlinedInput, Tooltip } from '@mui/material'

type FilterFieldProps = {
    placeholder: string
    icon_position: 'end' | 'start'
    onFilterChange: (filter: string) => void
    showTooltip?: boolean
    tooltipText?: string
    size?: 'small' | 'medium'
}

const FilterField: React.FC<FilterFieldProps> = ({
    icon_position,
    onFilterChange,
    placeholder,
    showTooltip = false,
    tooltipText = formatMessage('label.buscararquivosPasta'),
    size = 'medium'
}) => {
    const handleInputChange = (event: ChangeEvent<HTMLInputElement>) => {
        const { value } = event.target
        onFilterChange(value)
    }

    const searchIcon = (
        <IconButton
            size='small'
            edge={icon_position}>
            <span className='icon-search' />
        </IconButton>
    )

    return (
        // <Box className='box-title'>
        <FormControlUnio
            size={size}
            variant='outlined'
            // className='box-filtrar'
        >
            <OutlinedInput
                id='outlined-adornment-search'
                type='search'
                onChange={handleInputChange}
                placeholder={placeholder}
                startAdornment={
                    icon_position === 'start' ? (
                        <InputAdornment position='start'>
                            {showTooltip ? (
                                <Tooltip
                                    title={tooltipText}
                                    arrow>
                                    {searchIcon}
                                </Tooltip>
                            ) : (
                                searchIcon
                            )}
                        </InputAdornment>
                    ) : undefined
                }
                endAdornment={
                    icon_position === 'end' ? (
                        <InputAdornment position='end'>
                            {showTooltip ? (
                                <Tooltip
                                    title={tooltipText}
                                    arrow>
                                    {searchIcon}
                                </Tooltip>
                            ) : (
                                searchIcon
                            )}
                        </InputAdornment>
                    ) : undefined
                }
            />
        </FormControlUnio>
        // </Box>
    )
}

export default FilterField
