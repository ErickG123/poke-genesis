import { Injectable, signal } from '@angular/core';
import { Language, translations } from '../i18n/translations';

@Injectable({ providedIn: 'root' })
export class I18nService {
  readonly language = signal<Language>(this.readLanguage());

  t(key: string): string {
    return translations[this.language()][key] ?? key;
  }

  setLanguage(language: Language): void {
    this.language.set(language);
    globalThis.localStorage?.setItem('pg-language', language);
  }

  private readLanguage(): Language {
    return globalThis.localStorage?.getItem('pg-language') === 'en' ? 'en' : 'pt-BR';
  }
}
