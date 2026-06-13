import fs from 'fs';
import path from 'path';
import type { Core } from '@strapi/strapi';

const PROJECT_TOKEN_NAME = 'AI Travel Guide Automation';

const updateEnvFile = (key: string, value: string) => {
  const envPath = path.resolve(process.cwd(), '.env');
  const existing = fs.existsSync(envPath) ? fs.readFileSync(envPath, 'utf8') : '';
  const line = `${key}=${value}`;

  if (new RegExp(`^${key}=.+$`, 'm').test(existing)) {
    const updated = existing.replace(new RegExp(`^${key}=.*$`, 'm'), line);
    fs.writeFileSync(envPath, updated);
    return;
  }

  const prefix = existing.endsWith('\n') || existing.length === 0 ? existing : `${existing}\n`;
  fs.writeFileSync(envPath, `${prefix}${line}\n`);
};

export default {
  /**
   * An asynchronous register function that runs before
   * your application is initialized.
   *
   * This gives you an opportunity to extend code.
   */
  register(/* { strapi }: { strapi: Core.Strapi } */) {},

  /**
   * An asynchronous bootstrap function that runs before
   * your application gets started.
   *
   * This gives you an opportunity to set up your data model,
   * run jobs, or perform some special logic.
   */
  async bootstrap({ strapi }: { strapi: Core.Strapi }) {
    const i18n = strapi.plugin('i18n');

    if (i18n) {
      const localesService = i18n.service('locales');
      const desiredLocales = [
        { code: 'tr', name: 'Turkish (tr)' },
        { code: 'en', name: 'English (en)' },
      ];

      for (const locale of desiredLocales) {
        const exists = await localesService.findByCode(locale.code);
        if (!exists) {
          await localesService.create(locale);
          strapi.log.info(`Created i18n locale: ${locale.code}`);
        }
      }

      await localesService.setDefaultLocale({ code: 'tr' });
      strapi.log.info('Default i18n locale set to tr');
    }

    const tokenService = strapi.service('admin::api-token-content-api');
    const existingToken = await tokenService.getByName(PROJECT_TOKEN_NAME);

    if (!existingToken) {
      const token = await tokenService.create({
        kind: 'content-api',
        name: PROJECT_TOKEN_NAME,
        description: 'Full-access token for the Python scraper and media uploader.',
        type: 'full-access',
        lifespan: null,
      });

      updateEnvFile('STRAPI_API_TOKEN', token.accessKey);
      strapi.log.info('Created STRAPI_API_TOKEN in .env for automation scripts.');
    }
  },
};
