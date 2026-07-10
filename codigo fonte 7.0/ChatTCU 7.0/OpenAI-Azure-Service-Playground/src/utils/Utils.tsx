export const sleep = async (ms: number): Promise<void> => {
    await new Promise(resolve => setTimeout(resolve, ms))
}

export function isNullOrUndefined(valor: any) {
    return valor === null || typeof valor === 'undefined' || valor === ''
}

export function transformArrayStringToArray(list: any) {
    if (isNullOrUndefined(list) || !list.length) {
        return null
    }
    return typeof list === 'string' ? list.split(',').map(Number) : [list]
}
