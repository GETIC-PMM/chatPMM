import React from 'react'

import { TextField as MUITextField, TextFieldProps as MUITextFieldProps } from '@mui/material'

import './TextFieldUnio.scss'

interface TextFieldUnioProps extends Omit<MUITextFieldProps, 'size'> {
    size?: 'small' | 'medium' | 'large'
    className?: string
}

const TextFieldUnio: React.FC<TextFieldUnioProps> = ({
    size = 'medium',
    className = '',
    variant = 'outlined',
    multiline,
    ...props
}) => {
    // Mapear nossos tamanhos customizados para classes CSS
    // Se for multiline, não adiciona a classe de size que aplica altura fixa
    const sizeClass = multiline ? '' : `tcu-textfield-mui--${size}`
    const customClasses = ['tcu-textfield-mui', sizeClass, className].filter(Boolean).join(' ')

    const muiSize = size === 'large' ? 'medium' : size

    return (
        <MUITextField
            className={customClasses}
            fullWidth
            size={muiSize}
            variant={variant}
            multiline={multiline}
            {...props}
        />
    )
}

export default TextFieldUnio
