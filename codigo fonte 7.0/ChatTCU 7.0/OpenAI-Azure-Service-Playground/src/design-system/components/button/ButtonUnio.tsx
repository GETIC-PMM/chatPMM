import React from 'react'

import { Button as MUIButton, ButtonProps as MUIButtonProps } from '@mui/material'

import './ButtonUnio.scss'

interface CustomButtonProps extends Omit<MUIButtonProps, 'size'> {
    size?: 'small' | 'medium' | 'large'
}

const ButtonUnio: React.FC<CustomButtonProps> = ({ size = 'medium', className = '', sx, ...props }) => {
    // Mapear nossos tamanhos customizados para classes CSS
    const customClasses = ['tcu-button-mui', `tcu-button-mui--${size}`, className].filter(Boolean).join(' ')

    return (
        <MUIButton
            disableElevation
            className={customClasses}
            sx={{
                ...sx,
                // Garantir que nossos estilos customizados sejam aplicados
                '&.tcu-button-mui': {
                    textTransform: 'none',
                    fontWeight: 400,
                    borderRadius: '6px'
                }
            }}
            {...props}
        />
    )
}

export default ButtonUnio
