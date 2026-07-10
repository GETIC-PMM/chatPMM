import React from 'react'

import { Switch as MUISwitch, SwitchProps as MUISwitchProps, FormControlLabel } from '@mui/material'

import './ToggleUnio.scss'

interface ToggleUnioProps extends Omit<MUISwitchProps, 'size'> {
    /**
     * Tamanho do toggle
     * @default 'medium'
     */
    size?: 'small' | 'medium' | 'large'
    /**
     * Label do toggle (opcional)
     */
    label?: string
    /**
     * Posição do label
     * @default 'end'
     */
    labelPlacement?: 'start' | 'end' | 'top' | 'bottom'
    /**
     * Se o toggle está habilitado
     */
    checked?: boolean
    /**
     * Callback quando o toggle muda de estado
     */
    onChange?: (event: React.ChangeEvent<HTMLInputElement>, checked: boolean) => void
    /**
     * Se o toggle está desabilitado
     */
    disabled?: boolean
}

const ToggleUnio: React.FC<ToggleUnioProps> = ({
    size = 'medium',
    label,
    labelPlacement = 'end',
    className = '',
    checked,
    onChange,
    disabled = false,
    ...props
}) => {
    const customClasses = ['tcu-toggle-mui', `tcu-toggle-mui--${size}`, className].filter(Boolean).join(' ')

    const switchComponent = (
        <MUISwitch
            checked={checked}
            onChange={onChange}
            disabled={disabled}
            className={customClasses}
            {...props}
        />
    )

    // Se tiver label, retorna com FormControlLabel
    if (label) {
        return (
            <FormControlLabel
                control={switchComponent}
                label={label}
                labelPlacement={labelPlacement}
                disabled={disabled}
                className={`tcu-toggle-wrapper ${disabled ? 'tcu-toggle-wrapper--disabled' : ''}`}
            />
        )
    }

    // Caso contrário, retorna apenas o switch
    return switchComponent
}

export default ToggleUnio
