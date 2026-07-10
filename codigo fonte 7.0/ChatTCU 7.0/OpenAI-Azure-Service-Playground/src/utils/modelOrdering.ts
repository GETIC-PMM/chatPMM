import { ModelChat } from 'src/shared/interfaces/ModelChat'

const normalize = (s: string) =>
    s
        .normalize('NFKD')
        .replace(/\p{Diacritic}/gu, '')
        .toLowerCase()

const extractVersion = (name: string): number[] => {
    const s = normalize(name)
    const match = s.match(/(\d+(?:\.\d+){0,3})/)
    if (!match) return []
    return match[1].split('.').map(Number)
}

const compareVersionDesc = (a: number[], b: number[]): number => {
    const len = Math.max(a.length, b.length)
    for (let i = 0; i < len; i++) {
        const av = a[i] ?? 0
        const bv = b[i] ?? 0
        if (av !== bv) return bv - av
    }
    return 0
}

const compareSuffixPriority = (aName: string, bName: string): number => {
    const a = normalize(aName)
    const b = normalize(bName)

    // Higher number = more "final"/stable and should come first among same version.
    const score = (s: string) => {
        let v = 0
        if (s.includes('preview')) v -= 2
        if (s.includes('beta')) v -= 2
        if (s.includes('experimental')) v -= 3
        if (s.includes('instant')) v -= 1
        if (s.includes('flash')) v -= 1
        if (s.includes('mini')) v -= 1
        if (s.includes('pro')) v += 1
        return v
    }

    return score(b) - score(a)
}

export const compareModelsNewestFirst = (a: ModelChat, b: ModelChat): number => {
    const byVersion = compareVersionDesc(extractVersion(a.display_name ?? ''), extractVersion(b.display_name ?? ''))
    if (byVersion !== 0) return byVersion

    const bySuffix = compareSuffixPriority(a.display_name ?? '', b.display_name ?? '')
    if (bySuffix !== 0) return bySuffix

    return (a.display_name ?? '').localeCompare(b.display_name ?? '', 'pt-BR', { sensitivity: 'base' })
}
