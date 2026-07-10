import { IFile } from './Folder'

export interface ISelectedFiles {
    folder_id?: string
    folder_name: string
    selected_files: IFile[]
    is_folder_selected?: boolean
}
