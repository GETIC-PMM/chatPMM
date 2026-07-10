import React from 'react'
import { TextField, TextFieldProps } from '@mui/material'

export enum MaskType {
    PROCESSO = 'processo',
    CPF = 'cpf',
    CNPJ = 'cnpj',
    DATA = 'data',
    DATA_HORA = 'data_hora',
    CNPJ_ALFANUMERICO = 'cnpj_alfanumerico',
    CUSTOM = 'custom'
}

interface MaskedInputProps extends Omit<TextFieldProps, 'onChange'> {
    maskType: MaskType | string
    value: string | null | undefined
    onChange: (value: string) => void
    customMask?: (value: string) => string
}

// Mask: 000.000/0000-0
const formatProcessoNumber = (value: string): string => {
    const digits = value.replace(/\D/g, '')

    if (digits.length <= 3) {
        return digits
    } else if (digits.length <= 6) {
        return `${digits.slice(0, 3)}.${digits.slice(3)}`
    } else if (digits.length <= 10) {
        return `${digits.slice(0, 3)}.${digits.slice(3, 6)}/${digits.slice(6)}`
    } else {
        return `${digits.slice(0, 3)}.${digits.slice(3, 6)}/${digits.slice(6, 10)}-${digits.slice(10, 11)}`
    }
}

// Mask: 000.000.000-00
const formatCPF = (value: string): string => {
    const digits = value.replace(/\D/g, '')

    if (digits.length <= 3) {
        return digits
    } else if (digits.length <= 6) {
        return `${digits.slice(0, 3)}.${digits.slice(3)}`
    } else if (digits.length <= 9) {
        return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6)}`
    } else {
        return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9, 11)}`
    }
}

// Mask: 00.000.000/0000-00
const formatCNPJ = (value: string): string => {
    const digits = value.replace(/\D/g, '')

    if (digits.length <= 2) {
        return digits
    } else if (digits.length <= 5) {
        return `${digits.slice(0, 2)}.${digits.slice(2)}`
    } else if (digits.length <= 8) {
        return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5)}`
    } else if (digits.length <= 12) {
        return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8)}`
    } else {
        return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8, 12)}-${digits.slice(
            12,
            14
        )}`
    }
}

// Mask: dd/mm/yyyy
const formatData = (value: string): string => {
    const digits = value.replace(/\D/g, '')

    if (digits.length <= 2) {
        return digits
    } else if (digits.length <= 4) {
        return `${digits.slice(0, 2)}/${digits.slice(2)}`
    } else {
        return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4, 8)}`
    }
}

// Mask: dd/mm/yyyy hh:mm:ss
const formatDataHora = (value: string): string => {
    const digits = value.replace(/\D/g, '')

    if (digits.length <= 2) {
        return digits
    } else if (digits.length <= 4) {
        return `${digits.slice(0, 2)}/${digits.slice(2)}`
    } else if (digits.length <= 8) {
        return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4)}`
    } else if (digits.length <= 10) {
        return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4, 8)} ${digits.slice(8)}`
    } else if (digits.length <= 12) {
        return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4, 8)} ${digits.slice(8, 10)}:${digits.slice(
            10
        )}`
    } else {
        return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4, 8)} ${digits.slice(8, 10)}:${digits.slice(
            10,
            12
        )}:${digits.slice(12, 14)}`
    }
}

// Mask: 00.000.000/0000-00 (alfanumérico)
const formatCNPJAlfanumerico = (value: string): string => {
    const result = value.toUpperCase().slice(0, 18)

    if (result.length <= 2) {
        return result
    } else if (result.length <= 5) {
        return `${result.slice(0, 2)}.${result.slice(2)}`
    } else if (result.length <= 8) {
        return `${result.slice(0, 2)}.${result.slice(2, 5)}.${result.slice(5)}`
    } else if (result.length <= 12) {
        return `${result.slice(0, 2)}.${result.slice(2, 5)}.${result.slice(5, 8)}/${result.slice(8)}`
    } else {
        return `${result.slice(0, 2)}.${result.slice(2, 5)}.${result.slice(5, 8)}/${result.slice(8, 12)}-${result.slice(
            12,
            14
        )}`
    }
}

const getMaskFormatter = (maskType: string | MaskType, customMask?: (value: string) => string) => {
    switch (maskType) {
        case MaskType.PROCESSO:
            return formatProcessoNumber
        case MaskType.CPF:
            return formatCPF
        case MaskType.CNPJ:
            return formatCNPJ
        case MaskType.DATA:
            return formatData
        case MaskType.DATA_HORA:
            return formatDataHora
        case MaskType.CNPJ_ALFANUMERICO:
            return formatCNPJAlfanumerico
        case MaskType.CUSTOM:
            return customMask || ((v: string) => v)
        default:
            return (v: string) => v
    }
}

const getMaxLength = (maskType: string | MaskType): number => {
    switch (maskType) {
        case MaskType.PROCESSO:
            return 15 // 000.000/0000-0
        case MaskType.CPF:
            return 14 // 000.000.000-00
        case MaskType.CNPJ:
            return 18 // 00.000.000/0000-00
        case MaskType.DATA:
            return 10 // dd/mm/yyyy
        case MaskType.DATA_HORA:
            return 19 // dd/mm/yyyy hh:mm:ss
        case MaskType.CNPJ_ALFANUMERICO:
            return 18 // 00.000.000/0000-00
        default:
            return 255
    }
}

const getPlaceholder = (maskType: string | MaskType): string => {
    switch (maskType) {
        case MaskType.PROCESSO:
            return 'Ex: 000.497/2025-8'
        case MaskType.CPF:
            return 'Ex: 000.000.000-00'
        case MaskType.CNPJ:
            return 'Ex: 00.000.000/0000-00'
        case MaskType.DATA:
            return 'Ex: 31/12/2025'
        case MaskType.DATA_HORA:
            return 'Ex: 31/12/2025 23:59:59'
        case MaskType.CNPJ_ALFANUMERICO:
            return 'Ex: 00.000.000/0000-00'
        default:
            return ''
    }
}

const getInputMode = (
    maskType: string | MaskType
): 'text' | 'numeric' | 'decimal' | 'search' | 'email' | 'tel' | 'url' => {
    switch (maskType) {
        case MaskType.PROCESSO:
        case MaskType.CPF:
        case MaskType.CNPJ:
        case MaskType.DATA:
        case MaskType.DATA_HORA:
            return 'numeric'
        case MaskType.CNPJ_ALFANUMERICO:
            return 'text'
        default:
            return 'text'
    }
}

const MaskedInput = React.forwardRef<HTMLDivElement, MaskedInputProps>(
    ({ maskType, value, onChange, customMask, placeholder, inputProps, ...restProps }, ref) => {
        const formatter = getMaskFormatter(maskType, customMask)
        const maxLength = getMaxLength(maskType)
        const defaultPlaceholder = getPlaceholder(maskType)
        const inputMode = getInputMode(maskType)
        const safeValue = value ?? ''

        return (
            <TextField
                ref={ref}
                {...restProps}
                value={safeValue}
                onChange={e => onChange(formatter(e.target.value))}
                placeholder={placeholder || defaultPlaceholder}
                inputProps={{
                    ...inputProps,
                    maxLength,
                    inputMode
                }}
            />
        )
    }
)

MaskedInput.displayName = 'MaskedInput'

export default MaskedInput
