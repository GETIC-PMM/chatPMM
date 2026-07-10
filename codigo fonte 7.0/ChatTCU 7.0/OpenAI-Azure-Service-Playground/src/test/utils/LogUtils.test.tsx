import { isNullOrUndefined, transformArrayStringToArray } from 'src/utils/Utils'

test('isNullOrUndefined retorna false para valores válidos', () => {
    expect(isNullOrUndefined('Hello')).toBe(false)
    expect(isNullOrUndefined(123)).toBe(false)
    expect(isNullOrUndefined([1, 2, 3])).toBe(false)
})

test('transformArrayStringToArray converte string para array de números', () => {
    const result = transformArrayStringToArray('1,2,3')
    expect(result).toEqual([1, 2, 3])
})

test('transformArrayStringToArray retorna null para valor nulo ou indefinido', () => {
    expect(transformArrayStringToArray(null)).toBeNull()
    expect(transformArrayStringToArray(undefined)).toBeNull()
    expect(transformArrayStringToArray('')).toBeNull()
})

test('transformArrayStringToArray retorna um array quando é um valor não string', () => {
    expect(transformArrayStringToArray([1, 2, 3])).toEqual([[1, 2, 3]])
})
