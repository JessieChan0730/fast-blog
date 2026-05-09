export type PublicSiteConfigRequest = Record<string, never>

export interface PublicSiteConfigRead {
  copyrightText: string | null
  icpRecord: string | null
}
