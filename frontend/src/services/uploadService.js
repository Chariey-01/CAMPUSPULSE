import { api } from '../api/client'

export const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024

export function validateImageFile(file) {
  if (!file) {
    throw new Error('No file selected')
  }
  if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
    throw new Error('Only JPEG, PNG, WebP, and GIF images are allowed')
  }
  if (file.size > MAX_IMAGE_BYTES) {
    throw new Error('Image must be 5 MB or smaller')
  }
}

// Uploads a single image file: gets a short-lived signed credential from our
// own backend (proves the upload comes from a logged-in user), then sends
// the file straight to Cloudinary - our server never sees the image bytes,
// it only ever stores the secure_url this resolves to.
export async function uploadImage(file) {
  validateImageFile(file)

  const { signature, timestamp, api_key: apiKey, cloud_name: cloudName, folder } =
    await api.post('/api/uploads/signature', {
      content_type: file.type,
      file_size: file.size,
      filename: file.name,
    })

  const formData = new FormData()
  formData.append('file', file)
  formData.append('api_key', apiKey)
  formData.append('timestamp', timestamp)
  formData.append('signature', signature)
  formData.append('folder', folder)

  const response = await fetch(`https://api.cloudinary.com/v1_1/${cloudName}/image/upload`, {
    method: 'POST',
    body: formData,
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data?.error?.message || 'Image upload failed')
  }

  return data.secure_url
}
