export const isEmail = (s: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s)

export const isUrl = (s: string) => {
  try {
    new URL(s)
    return true
  } catch {
    return false
  }
}

export const isBlank = (s: string | null | undefined) =>
  s == null || s.trim().length === 0
