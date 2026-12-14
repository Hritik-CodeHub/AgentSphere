import { apiClient } from '../axios/apiClient.js'

export async function api(path, { method = 'GET', token, body } = {}) {
  const response = await apiClient.request({
    url: path,
    method,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    data: body,
  })
  if (response.status === 204) return null
  return response.data
}
