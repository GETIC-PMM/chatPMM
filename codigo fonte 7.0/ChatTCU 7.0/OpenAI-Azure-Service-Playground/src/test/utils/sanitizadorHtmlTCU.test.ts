import { sanitizarHTMLparaTCU } from 'src/infrastructure/utils/sanitizadorHtmlTCU'

describe('sanitizarHTMLparaTCU', () => {
    beforeEach(() => {
        jest.resetModules()
        require('dompurify').removeAllHooks()
    })

    it('should allow links from gov.br when domain restriction is on', () => {
        const html = '<a href="https://www.tcu.gov.br">Link para o TCU</a>'
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe('<a href="https://www.tcu.gov.br">Link para o TCU</a>')
    })

    it('should remove links from non-allowed domains and replace text', () => {
        const href = 'https://dcalixtoblog.wordpress.com/'
        const html = `<a href="${href}">LINK DE FORA</a>`
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe(`<a> [---LINK REMOVIDO POR SEGURANÇA: --${href}---]</a>`)
    })

    it('should remove script tags', () => {
        const html = "<p>Texto normal</p><script>alert('javascript malicioso');</script>"
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe('<p>Texto normal</p>')
    })

    it('should remove onerror attributes', () => {
        const html = "<img src='x' onerror='alert(\"xss\")' />"
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe('')
    })

    it('should remove onload attributes and style attributes', () => {
        const html =
            "<img src='https://example.com/img.jpg' onload='alert(\"imagem carregada com xss\")' style='display:block;'>"
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe('')
    })

    it('should not restrict domains if isRestringirDominios is false', () => {
        const html = '<a href="https://dcalixtoblog.wordpress.com/">LINK DE FORA</a>'
        const sanitized = sanitizarHTMLparaTCU(html, false)
        expect(sanitized).toBe('<a href="https://dcalixtoblog.wordpress.com/">LINK DE FORA</a>')
    })

    it('should allow only specified attributes', () => {
        const html = '<a href="/link" title="título">Link</a>'
        const sanitized = sanitizarHTMLparaTCU(html, false, ['a'], ['title'])
        expect(sanitized).toBe('<a title="título">Link</a>')
    })

    it('should handle invalid href attribute gracefully', () => {
        const href = 'http://[::1]:namedport' // Invalid URL
        const html = `<a href="${href}">Link Inválido</a>`
        const sanitized = sanitizarHTMLparaTCU(html, true)
        expect(sanitized).toBe(`<a> [---LINK REMOVIDO POR SEGURANÇA: --${href}---]</a>`)
    })
})
