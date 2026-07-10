import {
    adicionarMensagensAlerta,
    agruparChuncksPorTipo
} from '../../../../../pages/agent-page/agente-gabi-v2/services/GabiStreamService'
import { EChunkResponseType } from '../../../../../shared/enums/AgentPageEnums'
import { IChunkResponse } from '../../../../../shared/interfaces/AgentPageInterfaces'

describe('GabiStreamService', () => {
    describe('agruparChuncksPorTipo', () => {
        let mockSetResponseMap: jest.Mock
        let mockAdicionarMensagensChatContent: jest.Mock
        let mockExtrairMetadata: jest.Mock
        let mockHandleAlert: jest.Mock

        beforeEach(() => {
            mockSetResponseMap = jest.fn()
            mockAdicionarMensagensChatContent = jest.fn()
            mockExtrairMetadata = jest.fn()
            mockHandleAlert = jest.fn()
        })

        afterEach(() => {
            jest.clearAllMocks()
        })

        it('should handle single chunk type', () => {
            const mockParsedResponse: IChunkResponse[] = [
                { type_msg: 'MESSAGE', content: 'Single message' } as IChunkResponse
            ]

            const expectedGroupedResponse = {
                MESSAGE: [{ type_msg: 'MESSAGE', content: 'Single message' }]
            }

            agruparChuncksPorTipo(
                mockParsedResponse,
                mockSetResponseMap,
                mockAdicionarMensagensChatContent,
                mockExtrairMetadata,
                mockHandleAlert
            )

            expect(mockSetResponseMap).toHaveBeenCalledWith(expectedGroupedResponse)
            expect(mockAdicionarMensagensChatContent).toHaveBeenCalledWith(expectedGroupedResponse)
            expect(mockExtrairMetadata).toHaveBeenCalledWith(expectedGroupedResponse)
        })

        it('should preserve chunk properties when grouping', () => {
            const mockParsedResponse: IChunkResponse[] = [
                {
                    type_msg: 'MESSAGE',
                    content: 'Test message',
                    status_node: 'SUCCESS',
                    node_name: 'MSG'
                } as IChunkResponse,
                {
                    type_msg: 'METADATA',
                    content: 'Test metadata'
                } as IChunkResponse
            ]

            agruparChuncksPorTipo(
                mockParsedResponse,
                mockSetResponseMap,
                mockAdicionarMensagensChatContent,
                mockExtrairMetadata,
                mockHandleAlert
            )

            const groupedResponse = mockSetResponseMap.mock.calls[0][0]
            expect(groupedResponse.MESSAGE[0]).toEqual({
                type_msg: 'MESSAGE',
                content: 'Test message',
                status_node: 'SUCCESS',
                node_name: 'MSG'
            })
            expect(groupedResponse.METADATA[0]).toEqual({
                type_msg: 'METADATA',
                content: 'Test metadata'
            })
        })
    })
})
