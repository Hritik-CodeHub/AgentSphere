export function validateUrl(value) {
  try {
    new URL(value)
    return true
  } catch {
    return 'Enter a valid URL.'
  }
}
