import React from 'react'
import { FormControlUnio } from 'src/design-system'

import { InputLabel, Select, MenuItem } from '@mui/material'

// Componente customizado para o ícone do select
const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

const generateYears = (startYear: number, endYear: number): number[] => {
    const years: number[] = []
    for (let year = endYear; year >= startYear; year--) {
        years.push(year)
    }
    return years
}

const CURRENT_YEAR = new Date().getFullYear()
const YEARS_LIST = generateYears(2024, CURRENT_YEAR)

interface YearSelectorProps {
    initialYear?: number
    onYearChange: (year: number) => void
}

const YearSelector: React.FC<YearSelectorProps> = ({ initialYear = CURRENT_YEAR, onYearChange }) => {
    return (
        <FormControlUnio
            size='medium'
            sx={{ width: 200 }}>
            <InputLabel>Ano</InputLabel>
            <Select
                value={initialYear}
                onChange={e => {
                    const newYear = Number(e.target.value)
                    onYearChange(newYear)
                }}
                label='Ano'
                IconComponent={CustomIcon}>
                {YEARS_LIST.map(year => (
                    <MenuItem
                        key={year}
                        value={year}>
                        {year}
                    </MenuItem>
                ))}
            </Select>
        </FormControlUnio>
    )
}

export default YearSelector
