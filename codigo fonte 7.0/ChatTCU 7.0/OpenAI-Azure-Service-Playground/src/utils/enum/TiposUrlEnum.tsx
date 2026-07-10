export enum TipoUrlEnum {
    YOUTUBE = 'YouTube',
    INSTAGRAM = 'Instagram',
    GENERAL_URL = 'General URL',
    INVALID = 'Invalid URL'
}

/**
 * Retorna o tipo de URL
 * @param url
 */
export const getTipoURL = (url: string): TipoUrlEnum => {
    const webUrlRegex = /^(https?:\/\/)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})(:[0-9]+)?(\/\S*)?$/
    const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+/
    const instagramRegex = /^(https?:\/\/)?(www\.)?(instagram\.com)\/.+/

    if (youtubeRegex.test(url)) {
        return TipoUrlEnum.YOUTUBE
    } else if (instagramRegex.test(url)) {
        return TipoUrlEnum.INSTAGRAM
    } else if (webUrlRegex.test(url)) {
        return TipoUrlEnum.GENERAL_URL
    } else {
        return TipoUrlEnum.INVALID
    }
}

export const getPrefixoUrl = (url: string): string => {
    const tipoUrl = getTipoURL(url)
    switch (tipoUrl) {
        case TipoUrlEnum.YOUTUBE:
            return 'YouTube'
        case TipoUrlEnum.INSTAGRAM:
            return 'Instagram'
        case TipoUrlEnum.GENERAL_URL:
            return 'URL'
        case TipoUrlEnum.INVALID:
            return 'Link inválido'
    }
}
