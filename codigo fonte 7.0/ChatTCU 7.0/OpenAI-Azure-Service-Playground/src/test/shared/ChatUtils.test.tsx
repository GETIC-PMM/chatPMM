import { setInitialTitle } from '../../shared/utils/Chat'

describe('Chat Utils', () => {
    // describe('removeQuotes', () => {
    //     test('deve remover aspas duplas do texto', () => {
    //         expect(removeQuotes('"texto com aspas"')).toBe('texto com aspas')
    //     })

    //     test('deve remover aspas simples do texto', () => {
    //         expect(removeQuotes("'texto com aspas'")).toBe('texto com aspas')
    //     })

    //     test('deve retornar undefined quando texto é undefined', () => {
    //         expect(removeQuotes(undefined)).toBeUndefined()
    //     })

    //     test('deve retornar undefined quando recebe string vazia', () => {
    //         expect(removeQuotes('')).toBeUndefined()
    //     })
    // })

    describe('setInitialTitle', () => {
        test('deve truncar texto maior que 20 caracteres', () => {
            const texto = 'Este é um texto muito longo que deve ser truncado'
            expect(setInitialTitle(texto)).toBe('Este é um texto muit...')
        })

        test('deve retornar texto menor que 20 caracteres com ...', () => {
            const texto = 'Texto curto'
            expect(setInitialTitle(texto)).toBe('Texto curto...')
        })
    })

    // describe('escapeBraces', () => {
    //     test('deve escapar chaves simples para duplas', () => {
    //         expect(escapeBraces('teste {variavel}')).toBe('teste {{variavel}}')
    //     })

    //     test('deve escapar múltiplas chaves', () => {
    //         expect(escapeBraces('teste {var1} e {var2}')).toBe('teste {{var1}} e {{var2}}')
    //     })

    //     test('deve escapar chaves aninhadas', () => {
    //         expect(escapeBraces('teste {{variavel}}')).toBe('teste {{{{variavel}}}}')
    //     })

    //     test('deve retornar undefined quando texto é undefined', () => {
    //         expect(escapeBraces(undefined)).toBeUndefined()
    //     })

    //     test('deve retornar string vazia quando recebe string vazia', () => {
    //         expect(escapeBraces('')).toBe('')
    //     })

    //     test('deve escapar apenas chaves de abertura', () => {
    //         expect(escapeBraces('teste {variavel')).toBe('teste {{variavel')
    //     })

    //     test('deve escapar apenas chaves de fechamento', () => {
    //         expect(escapeBraces('teste variavel}')).toBe('teste variavel}}')
    //     })

    //     test('deve tratar texto sem chaves', () => {
    //         expect(escapeBraces('texto sem chaves')).toBe('texto sem chaves')
    //     })

    //     test('deve escapar chaves em texto complexo com JSON-like', () => {
    //         const jsonLike = '{"nome": "teste", "valor": 123}'
    //         expect(escapeBraces(jsonLike)).toBe('{{"nome": "teste", "valor": 123}}')
    //     })
    // })
})
