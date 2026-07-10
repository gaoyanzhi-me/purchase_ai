import api from './index'

export interface FileUploadResult {
  file_id: string
  file_name: string
  file_size: number
  file_path: string
  file_url: string
  doc_type: string
}

export function uploadFileApi(file: File): Promise<FileUploadResult> {
  const formData = new FormData()
  formData.append('file', file)

  return api.post('/upload/file', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  })
}
