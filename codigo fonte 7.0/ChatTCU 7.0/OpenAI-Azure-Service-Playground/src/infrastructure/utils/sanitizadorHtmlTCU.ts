import DOMPurify from 'dompurify'
/**
 * Sanitiza o conteúdo HTML com regras específicas para o TCU (Tribunal de Contas da União).
 * Previne a execução de scripts e a inclusão de conteúdo malicioso.
 *
 * Esta função é implementada usando um closure para evitar sobrecarga desnecessária
 * e garantir que o hook para sanitizar links seja adicionado apenas uma vez durante
 * o ciclo de vida da aplicação. O closure encapsula o estado e a lógica para configurar o sanitizador.
 *
 * @param html - A string HTML a ser sanitizada.
 * @param isRestringirDominios - Um booleano indicando se deve restringir links
 *                               a domínios específicos (`gov.br`).
 * @param tagsPermitidas - Um array de tags HTML permitidas. Se não fornecido,
 *                         usa um conjunto padrão de tags
 * @param atributosPermitidos - Um array de atributos HTML permitidos. Se não fornecido,
 *                              usa `['href']` como padrão.
 *
 * @returns A string HTML sanitizada.
 **/
const criarSanitizadorTCU = () => {
    let hookAdicionado = false
    const configurarHook = () => {
        if (hookAdicionado) return

        const DOMINIOS_PERMITIDOS = ['gov.br']

        DOMPurify.addHook('afterSanitizeAttributes', node => {
            //DOMPurify.addHook('uponSanitizeAttribute', node => {
            if (node.tagName === 'A' && node.hasAttribute('href')) {
                const href = node.getAttribute('href')

                if (href) {
                    try {
                        // aqui a gente tenta criar uma URL pra extrair o hostname, mesmo que o href seja relativo. A base é só um placeholder,
                        // pq a gente só quer o hostname. uma maneira de evitar uma tentative de fazer http://site.com/burla/gov.br/?malicioso=xxx
                        // que é uma técnica de ataque onde o atacante tenta burlar a validação de domínio usando um URL relativo.
                        // https://developer.mozilla.org/pt-BR/docs/Web/API/URL/hostname
                        const url = new URL(href, 'http://base')
                        if (!DOMINIOS_PERMITIDOS.some(dominio => url.hostname.endsWith(dominio))) {
                            console.log(`Link removido por segurança: ${href}`)
                            node.textContent = ` [---LINK REMOVIDO POR SEGURANÇA: --${href}---]`
                            node.removeAttribute('href')
                        }
                    } catch {
                        console.log(`Link removido por segurança: ${href}`)
                        node.removeAttribute('href')
                        node.textContent = ` [---LINK REMOVIDO POR SEGURANÇA: --${href}---]`
                    }
                }
            }
        })
        hookAdicionado = true
    }

    return (html: string, isRestringirDominios: boolean, tagsPermitidas?: string[], atributosPermitidos?: string[]) => {
        let tags = tagsPermitidas
        if (!tags || tags.length === 0) {
            tags = [
                'b',
                'i',
                'u',
                'a',
                'p',
                'br',
                'ul',
                'ol',
                'li',
                's',
                'blockquote',
                'sub',
                'sup',
                'strong',
                'em',
                'div',
                'imagem_interpretada',
                'hashid_imagem'
            ]
        }

        let atributos = atributosPermitidos
        if (!atributos || atributos.length === 0) {
            atributos = ['href']
        }

        if (isRestringirDominios) {
            configurarHook()
        } else if (hookAdicionado) {
            // preciso remover o hook para evitar que ele seja aplicado quando não for necessário.
            DOMPurify.removeAllHooks()
            hookAdicionado = false
        }

        return DOMPurify.sanitize(html, { ALLOWED_TAGS: tags, ALLOWED_ATTR: atributos })
    }
}

export const sanitizarHTMLparaTCU = criarSanitizadorTCU()
