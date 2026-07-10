import {
    createErrorId,
    isAudioOrVideoFile,
    bodyContructor,
    groupFilesByFolder
} from '../../../../../pages/agent-page/agente-gabi-v2/utils/GabiUtils'
import { IFile, IAudioVideoFile } from '../../../../../pages/agent-page/agente-gabi-v2/types/GabiTypes'
import { ModelChat } from '../../../../../shared/interfaces/ModelChat'

describe('GabiUtils', () => {
    describe('createErrorId', () => {
        it('should generate different IDs for different error messages', () => {
            const message1 = 'Error message 1'
            const message2 = 'Error message 2'
            const id1 = createErrorId(message1)
            const id2 = createErrorId(message2)
            expect(id1).not.toBe(id2)
        })

        it('should handle empty string', () => {
            const id = createErrorId('')
            expect(id).toBe('err-0')
        })

        it('should handle special characters', () => {
            const message = 'Error with special chars: @#$%^&*()'
            const id = createErrorId(message)
            expect(id).toMatch(/^err-\d+$/)
        })
    })

    describe('isAudioOrVideoFile', () => {
        it('should return true for audio file by tipo_midia', () => {
            const file: IFile = {
                nome: 'test.txt',
                tipo_midia: 'audio/mp3'
            }
            expect(isAudioOrVideoFile(file)).toBe(true)
        })

        it('should return true for video file by tipo_midia', () => {
            const file: IFile = {
                nome: 'test.txt',
                tipo_midia: 'video/mp4'
            }
            expect(isAudioOrVideoFile(file)).toBe(true)
        })

        it('should return true for audio file by extension', () => {
            const file: IFile = {
                nome: 'audio.mp3'
            }
            expect(isAudioOrVideoFile(file)).toBe(true)
        })

        it('should return true for video file by extension', () => {
            const file: IFile = {
                nome: 'video.mp4'
            }
            expect(isAudioOrVideoFile(file)).toBe(true)
        })

        it('should handle case insensitive extensions', () => {
            const file: IFile = {
                nome: 'VIDEO.MP4'
            }
            expect(isAudioOrVideoFile(file)).toBe(true)
        })

        it('should return false for non-audio/video file', () => {
            const file: IFile = {
                nome: 'document.pdf',
                tipo_midia: 'application/pdf'
            }
            expect(isAudioOrVideoFile(file)).toBe(false)
        })

        it('should return false when file has no nome and no tipo_midia', () => {
            const file: IFile = {}
            expect(isAudioOrVideoFile(file)).toBe(false)
        })

        it('should test all supported audio extensions', () => {
            const audioExtensions = ['.mp3', '.wav', '.ogg', '.m4a', '.aac', '.flac']
            audioExtensions.forEach(ext => {
                const file: IFile = { nome: `audio${ext}` }
                expect(isAudioOrVideoFile(file)).toBe(true)
            })
        })

        it('should test all supported video extensions', () => {
            const videoExtensions = ['.mp4', '.avi', '.mov', '.wmv', '.mkv', '.webm']
            videoExtensions.forEach(ext => {
                const file: IFile = { nome: `video${ext}` }
                expect(isAudioOrVideoFile(file)).toBe(true)
            })
        })
    })

    describe('bodyContructor', () => {
        const mockModel: ModelChat = {
            name: 'GPT-4',
            description: 'Test model',
            icon: 'icon',
            is_beta: false,
            is_legacy: false,
            max_words: 60000,
            inputs: {
                audio: true,
                image: true,
                text: true,
                video: false
            },
            outputs: {
                audio: false,
                image: false,
                text: true,
                video: false
            }
        }

        it('should construct body with all parameters', () => {
            const result = bodyContructor('test content', 'file.pdf', mockModel, 0.7, 5, 'system prompt', 'uuid-1234')

            expect(result).toEqual({
                stream: true,
                prompt_usuario: 'test content',
                prompt_sistema: 'system prompt',
                arquivos_selecionados: ['file.pdf'],
                arquivos_selecionados_prontos: ['file.pdf'],
                temperature: 0.7,
                top_documento: 5,
                llm: 'GPT-4',
                correlacao_chamada_id: 'uuid-1234',
                incluir_steps: true
            })
        })

        it('should handle undefined model', () => {
            const result = bodyContructor('test content', 'file.pdf', undefined, 0.5, 3)

            expect(result.llm).toBeUndefined()
        })

        it('should handle missing prompt_sistema', () => {
            const result = bodyContructor('test content', 'file.pdf', mockModel, 0.8, 4)

            expect(result.prompt_sistema).toBe('')
        })

        it('should handle empty strings', () => {
            const result = bodyContructor('', '', mockModel, 0, 0, '')

            expect(result).toEqual({
                stream: true,
                prompt_usuario: '',
                prompt_sistema: '',
                arquivos_selecionados: [''],
                arquivos_selecionados_prontos: [''],
                temperature: 0,
                top_documento: 0,
                llm: 'GPT-4',
                correlacao_chamada_id: undefined,
                incluir_steps: true
            })
        })
    })

    describe('groupFilesByFolder', () => {
        it('should group files by folder', () => {
            const file: IFile = {
                nome: 'document.pdf',
                tipo_midia: 'application/pdf'
            }
            const files: IAudioVideoFile[] = [
                { id: '1', name: 'file1.mp3', folder: 'audio', folderId: 'audio/mp3', file: file },
                { id: '2', name: 'file2.mp4', folder: 'video', folderId: 'video/mp4', file: file },
                { id: '3', name: 'file3.mp3', folder: 'audio', folderId: 'audio/mp3', file: file }
            ]

            const result = groupFilesByFolder(files)

            expect(result).toEqual({
                audio: [
                    { id: '1', name: 'file1.mp3', folder: 'audio', folderId: 'audio/mp3', file: file },
                    { id: '3', name: 'file3.mp3', folder: 'audio', folderId: 'audio/mp3', file: file }
                ],
                video: [{ id: '2', name: 'file2.mp4', folder: 'video', folderId: 'video/mp4', file: file }]
            })
        })

        it('should handle empty array', () => {
            const result = groupFilesByFolder([])
            expect(result).toEqual({})
        })

        it('should handle single file', () => {
            const file: IFile = {
                nome: 'document.pdf',
                tipo_midia: 'application/pdf'
            }
            const files: IAudioVideoFile[] = [
                { id: '1', name: 'file1.mp3', folder: 'music', folderId: 'audio/mp3', file: file }
            ]

            const result = groupFilesByFolder(files)

            expect(result).toEqual({
                music: [{ id: '1', name: 'file1.mp3', folder: 'music', folderId: 'audio/mp3', file: file }]
            })
        })

        it('should handle files with same folder name', () => {
            const file: IFile = {
                nome: 'document.pdf',
                tipo_midia: 'application/pdf'
            }
            const files: IAudioVideoFile[] = [
                { id: '1', name: 'file1.mp3', folder: 'media', folderId: 'audio/mp3', file: file },
                { id: '2', name: 'file2.mp4', folder: 'media', folderId: 'audio/mp3', file: file },
                { id: '3', name: 'file3.mp3', folder: 'media', folderId: 'audio/mp3', file: file }
            ]

            const result = groupFilesByFolder(files)

            expect(result.media).toHaveLength(3)
            expect(Object.keys(result)).toHaveLength(1)
        })
    })
})
