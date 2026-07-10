export interface ModelChat {
    name: string
    display_name: string
    description: string
    icon: any
    is_beta: boolean
    is_legacy: boolean
    max_words: number
    selected?: boolean
    inputs: InputsOutputs
    outputs: InputsOutputs
    reasoning_support?: boolean
    output_reasoning?: boolean
    web_search_support?: boolean
}

interface InputsOutputs {
    audio: boolean
    image: boolean
    text: boolean
    video: boolean
}
