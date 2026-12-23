---
paths: ["src/**/*.{astro,tsx,jsx,ts,js,vue,svelte,html,css,mdx,md}", "public/**", "*.config.{mjs,js,ts}", "index.html"]
---
# Web quality (Pocket Studio rule)

- Use the site's existing framework and libraries; a new dependency is an owner decision.
- Every route: unique `<title>` and meta description, canonical, Open Graph + Twitter tags; i18n
  routes get `hreflang`. Content a crawler needs must be in the served HTML (SSG/SSR/prerender).
- Accessibility AA: contrast, focus states, keyboard navigation, alt text, landmarks, reduced motion.
- Performance: responsive, compressed images with dimensions; fonts with `font-display`; no layout
  shift; measure Lighthouse lab numbers before and after and label them as lab data.
- Brand separation: this site's brand card decides voice and style; never reuse another brand's.
- Secrets only from env; deploys, DNS and hosting changes need the owner's yes.
