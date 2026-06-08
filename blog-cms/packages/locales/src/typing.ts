export type SupportedLanguagesType = 'en-US' | 'zh-CN';

export type LocaleMessageValue = LocaleMessages | string;

export interface LocaleMessages {
  [key: string]: LocaleMessageValue;
}

export type ImportLocaleFn = () => Promise<{ default: LocaleMessages }>;

export type LoadMessageFn = (
  lang: SupportedLanguagesType,
) => Promise<LocaleMessages | undefined>;

export interface LocaleSetupOptions {
  /**
   * Default language
   * @default zh-CN
   */
  defaultLocale?: SupportedLanguagesType;
  /**
   * Load message function
   * @param lang
   * @returns
   */
  loadMessages?: LoadMessageFn;
  /**
   * Whether to warn when the key is not found
   */
  missingWarn?: boolean;
}
