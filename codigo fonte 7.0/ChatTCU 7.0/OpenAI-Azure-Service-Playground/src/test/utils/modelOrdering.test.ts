import { compareModelsNewestFirst } from 'src/utils/modelOrdering'

const m = (display_name: string) => ({ display_name } as any)

describe('compareModelsNewestFirst', () => {
    it('orders Gemini by version desc (3.1 before 2.5)', () => {
        const models = [m('Gemini 2.5 Flash'), m('Gemini 3.1 Pro')]
        const ordered = [...models].sort(compareModelsNewestFirst)
        expect(ordered.map(x => x.display_name)).toEqual(['Gemini 3.1 Pro', 'Gemini 2.5 Flash'])
    })

    it('orders Gemini hyphenated names by version desc', () => {
        const models = [m('Gemini-2.5-flash'), m('Gemini-3.1-pro-preview')]
        const ordered = [...models].sort(compareModelsNewestFirst)
        expect(ordered.map(x => x.display_name)).toEqual(['Gemini-3.1-pro-preview', 'Gemini-2.5-flash'])
    })

    it('keeps fallback deterministic when versions are equal', () => {
        const models = [m('Gemini 2.5 Flash'), m('Gemini 2.5 Pro')]
        const ordered = [...models].sort(compareModelsNewestFirst)
        expect(ordered.map(x => x.display_name)).toEqual(['Gemini 2.5 Pro', 'Gemini 2.5 Flash'])
    })
})
