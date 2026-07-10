export const decodeString = (value: string): string => {
    if (!value) {
        return ''
    }

    // Tenta decodificar a string como ISO-8859-1 e depois para UTF-8.
    // Essa é a combinação que corrige o "mojibake" (caracteres corrompidos).
    try {
        const bytes = new Uint8Array(value.length)
        for (let i = 0; i < value.length; i++) {
            bytes[i] = value.charCodeAt(i)
        }
        return new TextDecoder('utf-8').decode(bytes)
    } catch (error) {
        console.error('Failed to decode string:', error)
        return value
    }
}

export const formatUserName = (name: string): string => {
    if (!name) {
        return ''
    }

    const nameFormatted = decodeString(name)
    return nameFormatted
}
