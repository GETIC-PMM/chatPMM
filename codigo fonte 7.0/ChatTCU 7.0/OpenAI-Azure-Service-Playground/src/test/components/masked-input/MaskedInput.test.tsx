import React from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import MaskedInput from '../../../components/masked-input/MaskedInput'
import { MaskType } from '../../../components/masked-input/MaskedInput'

describe('MaskedInput', () => {
    describe('Renderização básica', () => {
        it('renderiza o campo de entrada corretamente', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    label='Número do Processo'
                />
            )

            expect(screen.getByLabelText('Número do Processo')).toBeInTheDocument()
        })

        it('exibe o placeholder padrão para máscara processo', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 000.497/2025-8')
        })

        it('exibe placeholder customizado quando fornecido', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    placeholder='Digite aqui'
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Digite aqui')
        })

        it('renderiza com valor inicial', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value='000.497/2025-8'
                    onChange={onChange}
                />
            )

            expect(screen.getByDisplayValue('000.497/2025-8')).toBeInTheDocument()
        })
    })

    describe('Máscara tipo PROCESSO', () => {
        it('formata números como processo (000.000/0000-0)', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '00049720258') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.PROCESSO}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('000.497/2025'))).toBe(true)
        })

        it('remove caracteres não numéricos', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '000a497b2025c8') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.PROCESSO}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('497/2025'))).toBe(true)
        })

        it('limita entrada a 15 caracteres', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(15)
        })

        it('utiliza inputMode numeric', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('numeric')
        })
    })

    describe('Máscara tipo CPF', () => {
        it('formata números como CPF (000.000.000-00)', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '12345678901') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.CPF}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('456.789'))).toBe(true)
        })

        it('exibe placeholder correto para CPF', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 000.000.000-00')
        })

        it('limita entrada a 14 caracteres para CPF', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(14)
        })

        it('utiliza inputMode numeric para CPF', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('numeric')
        })
    })

    describe('Máscara tipo CNPJ', () => {
        it('formata números como CNPJ (00.000.000/0000-00)', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.CNPJ}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '12345678000195') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.CNPJ}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('678/0001'))).toBe(true)
        })

        it('exibe placeholder correto para CNPJ', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 00.000.000/0000-00')
        })

        it('limita entrada a 18 caracteres para CNPJ', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(18)
        })

        it('utiliza inputMode numeric para CNPJ', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('numeric')
        })
    })

    describe('Máscara tipo DATA', () => {
        it('formata números como DATA (dd/mm/yyyy)', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.DATA}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '31122025') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.DATA}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('31/12/2025'))).toBe(true)
        })

        it('exibe placeholder correto para DATA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 31/12/2025')
        })

        it('limita entrada a 10 caracteres para DATA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(10)
        })

        it('utiliza inputMode numeric para DATA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('numeric')
        })
    })

    describe('Máscara tipo DATA_HORA', () => {
        it('formata números como DATA_HORA (dd/mm/yyyy hh:mm:ss)', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.DATA_HORA}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '31122025235959') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.DATA_HORA}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('31/12/2025 23:59:59'))).toBe(true)
        })

        it('exibe placeholder correto para DATA_HORA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA_HORA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 31/12/2025 23:59:59')
        })

        it('limita entrada a 19 caracteres para DATA_HORA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA_HORA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(19)
        })

        it('utiliza inputMode numeric para DATA_HORA', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA_HORA}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('numeric')
        })
    })

    describe('Máscara tipo CNPJ_ALFANUMERICO', () => {
        it('formata alfanumérico como CNPJ (00.000.000/0000-00)', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ_ALFANUMERICO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, 'ab12345678000195')

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('A'))).toBe(true)
        })

        it('converte letras para maiúsculas', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ_ALFANUMERICO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, 'abc')

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('A'))).toBe(true)
            expect(allCalls.some(call => call.includes('B'))).toBe(true)
        })

        it('exibe placeholder correto para CNPJ_ALFANUMERICO', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ_ALFANUMERICO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('Ex: 00.000.000/0000-00')
        })

        it('limita entrada a 18 caracteres para CNPJ_ALFANUMERICO', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ_ALFANUMERICO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(18)
        })

        it('utiliza inputMode text para CNPJ_ALFANUMERICO', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CNPJ_ALFANUMERICO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('text')
        })
    })

    describe('Máscara customizada', () => {
        it('aplica máscara customizada quando fornecida', async () => {
            const customMask = (value: string) => `[${value}]`
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CUSTOM}
                    value=''
                    onChange={onChange}
                    customMask={customMask}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, 'teste')

            expect(onChange).toHaveBeenCalled()
            const lastCall = onChange.mock.calls[onChange.mock.calls.length - 1][0]
            expect(lastCall).toMatch(/\[.*e\]/)
        })

        it('usa inputMode text para máscara customizada padrão', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CUSTOM}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.inputMode).toBe('text')
        })

        it('limita maxLength a 255 para máscara customizada padrão', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CUSTOM}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.maxLength).toBe(255)
        })

        it('utiliza placeholder padrão para máscara customizada sem customMask', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CUSTOM}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.placeholder).toBe('')
        })
    })

    describe('Props do Material UI', () => {
        it('passa props adicionais do TextField ao componente', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    size='small'
                    variant='filled'
                />
            )

            expect(screen.getByDisplayValue('')).toBeInTheDocument()
        })

        it('suporta error e helperText do Material UI', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    error
                    helperText='Campo obrigatório'
                />
            )

            expect(screen.getByText('Campo obrigatório')).toBeInTheDocument()
        })

        it('suporta required do Material UI', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    required
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.required).toBe(true)
        })
    })

    describe('Callback onChange', () => {
        it('chama onChange com valor formatado ao digitar', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, '1')

            expect(onChange).toHaveBeenCalledWith('1')
        })

        it('chama onChange com valor vazio ao limpar o campo', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value='123.456.789-01'
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('123.456.789-01') as HTMLInputElement
            await userEvent.clear(input)

            expect(onChange).toHaveBeenCalledWith('')
        })

        it('formata o valor antes de chamar onChange durante digitação', async () => {
            let value = ''
            const onChange = jest.fn((newValue: string) => {
                value = newValue
            })
            const { rerender } = render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value={value}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement

            for (const char of '00049720258') {
                await userEvent.type(input, char)
                rerender(
                    <MaskedInput
                        maskType={MaskType.PROCESSO}
                        value={value}
                        onChange={onChange}
                    />
                )
            }

            expect(onChange).toHaveBeenCalled()
            const allCalls = onChange.mock.calls.map(call => call[0])
            expect(allCalls.some(call => call.includes('000.497/2025'))).toBe(true)
        })
    })

    describe('ForwardRef', () => {
        it('permite acesso ao elemento DOM através de ref', () => {
            const onChange = jest.fn()
            const ref = React.createRef<HTMLDivElement>()
            render(
                <MaskedInput
                    ref={ref}
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                />
            )

            expect(ref.current).toBeInstanceOf(HTMLDivElement)
        })
    })

    describe('Casos extremos', () => {
        it('lida com entrada contendo apenas símbolos especiais', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, '!@#$%^&*()')

            expect(onChange).toHaveBeenCalledWith('')
        })

        it('lida com entrada de espaços em branco', async () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value=''
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            await userEvent.type(input, '   ')

            expect(onChange).toHaveBeenCalledWith('')
        })

        it('mantém formatação correta com valor parcial', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.DATA}
                    value='31/12'
                    onChange={onChange}
                />
            )

            expect(screen.getByDisplayValue('31/12')).toBeInTheDocument()
        })

        it('dispõe corretamente de múltiplas instâncias do componente', () => {
            const onChange1 = jest.fn()
            const onChange2 = jest.fn()
            render(
                <>
                    <MaskedInput
                        maskType={MaskType.CPF}
                        value=''
                        onChange={onChange1}
                        label='CPF'
                    />
                    <MaskedInput
                        maskType={MaskType.CNPJ}
                        value=''
                        onChange={onChange2}
                        label='CNPJ'
                    />
                </>
            )

            expect(screen.getByLabelText('CPF')).toBeInTheDocument()
            expect(screen.getByLabelText('CNPJ')).toBeInTheDocument()
        })

        it('converte valor null para string vazia', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value={null}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.value).toBe('')
        })

        it('converte valor undefined para string vazia', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.CPF}
                    value={undefined}
                    onChange={onChange}
                />
            )

            const input = screen.getByDisplayValue('') as HTMLInputElement
            expect(input.value).toBe('')
        })
    })

    describe('Integração com props inputProps', () => {
        it('permite customizar inputProps mantendo maxLength e inputMode', () => {
            const onChange = jest.fn()
            render(
                <MaskedInput
                    maskType={MaskType.PROCESSO}
                    value=''
                    onChange={onChange}
                    inputProps={{
                        'aria-label': 'Processo'
                    }}
                />
            )

            const input = screen.getByLabelText('Processo') as HTMLInputElement
            expect(input.maxLength).toBe(15)
            expect(input.inputMode).toBe('numeric')
        })
    })
})
