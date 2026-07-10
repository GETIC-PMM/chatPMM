import React from 'react'

import { Checkbox as MUICheckbox, CheckboxProps as MUICheckboxProps, SvgIcon } from '@mui/material'

import './CheckboxUnio.scss'

// Ícone customizado para checkbox não selecionado
const UncheckedIcon = () => (
    <SvgIcon className='tcu-checkbox-unchecked'>
        <rect
            x='2'
            y='2'
            width='20'
            height='20'
            rx='4'
            ry='4'
            fill='transparent'
            stroke='currentColor'
            strokeWidth='1'
        />
    </SvgIcon>
)

// Ícone customizado para checkbox selecionado
const CheckedIcon = () => (
    <SvgIcon className='tcu-checkbox-checked'>
        <rect
            x='2'
            y='2'
            width='20'
            height='20'
            rx='4'
            ry='4'
            fill='currentColor'
            stroke='currentColor'
            strokeWidth='1'
        />
        <foreignObject
            x='5'
            y='5'
            width='14'
            height='14'>
            <span
                className='icon-check'
                style={{
                    color: 'white',
                    fontSize: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    width: '100%',
                    height: '100%'
                }}
            />
        </foreignObject>
    </SvgIcon>
)

// Ícone customizado para checkbox indeterminado
const IndeterminateIcon = () => (
    <SvgIcon className='tcu-checkbox-indeterminate'>
        <rect
            x='2'
            y='2'
            width='20'
            height='20'
            rx='4'
            ry='4'
            fill='currentColor'
            stroke='currentColor'
            strokeWidth='1'
        />
        <rect
            x='6'
            y='10'
            width='12'
            height='2'
            fill='white'
        />
    </SvgIcon>
)

const CheckboxUnio: React.FC<MUICheckboxProps> = ({ className = '', sx, ...props }) => {
    const customClasses = ['tcu-checkbox-mui', className].filter(Boolean).join(' ')

    return (
        <MUICheckbox
            className={customClasses}
            icon={<UncheckedIcon />}
            checkedIcon={<CheckedIcon />}
            indeterminateIcon={<IndeterminateIcon />}
            sx={{
                ...sx,
                '&.tcu-checkbox-mui': {
                    borderRadius: '4px',
                    color: '#717172'
                }
            }}
            {...props}
        />
    )
}

export default CheckboxUnio
