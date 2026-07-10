import {
    FormControl,
    OutlinedInput,
    OutlinedInputProps,
    InputLabel,
    FormHelperText,
    FormControlProps
} from '@mui/material'
import React from 'react'

import './FormControlUnio.scss'

interface FormControlUnioProps extends Omit<FormControlProps, 'children' | 'size'> {
    size?: 'small' | 'medium' | 'large'
    className?: string
    label?: string
    helperText?: string
    // Props do OutlinedInput
    inputProps?: OutlinedInputProps
    // Para casos complexos como Select ou componentes customizados
    children?: React.ReactNode
}

const FormControlUnio: React.FC<FormControlUnioProps> = ({
    size = 'medium',
    className = '',
    label,
    helperText,
    inputProps = {},
    children,
    ...formControlProps
}) => {
    const customClasses = ['tcu-form-control-mui', `tcu-form-control-mui--${size}`, className].filter(Boolean).join(' ')

    return (
        <FormControl
            fullWidth
            className={customClasses}
            {...formControlProps}>
            {label && <InputLabel>{label}</InputLabel>}
            {children || (
                <OutlinedInput
                    label={label}
                    {...inputProps}
                />
            )}
            {helperText && <FormHelperText>{helperText}</FormHelperText>}
        </FormControl>
    )
}

export default FormControlUnio
