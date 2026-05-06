/**
 * Compact number formatter shared by view counts, like counts, etc.
 * Examples: 1234 → "1.2K", 1_200_000 → "1.2M".
 */
const compact = new Intl.NumberFormat('en', {
  notation: 'compact',
  maximumFractionDigits: 1,
})

export function formatViews(n: number | undefined | null): string {
  if (n == null || Number.isNaN(n)) return '0'
  return compact.format(n)
}
