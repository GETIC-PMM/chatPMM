export const removeQuotes = (text?: string) => {
    if (!text) return
    return text.replace(/["']/g, '')
}

export const setInitialTitle = (text: string) => {
    return text.slice(0, 20) + '...'
}

export const escapeBraces = (text?: string) => {
    if (!text) return text
    return text.replace(/{/g, '{{').replace(/}/g, '}}')
}
