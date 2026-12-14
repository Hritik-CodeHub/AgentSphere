import axios from 'axios'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  headers: { Accept: 'application/json' },
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    const message = Array.isArray(detail)
      ? detail.map((entry) => entry.msg || 'Invalid input').join('. ')
      : detail || (status ? `Request failed (${status})` : error.message)
    const authHint = status === 401 ? ' Check the agent key in settings.' : ''

    return Promise.reject(new Error(`${message}${authHint}`))
  },
)
