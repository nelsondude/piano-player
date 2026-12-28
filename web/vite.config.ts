import { defineConfig } from 'vite-plus';

// Checks and tests only. The site is plain files in public/, served as they are, so there is no build.
export default defineConfig({
  test: { include: ['test/*.test.js'] },
  fmt: {
    printWidth: 120,
    singleQuote: true,
    arrowParens: 'avoid',
    ignorePatterns: [
      'public/songs',
      'public/piano',
      'public/rhodes',
      'public/index.html',
      'backing',
      'station.json',
      'test/*.mjs',
      '**/*.md',
    ],
  },
  lint: {
    ignorePatterns: ['public/songs', 'public/piano', 'public/rhodes', 'backing'],
    rules: { 'no-unused-expressions': ['warn', { allowShortCircuit: true, allowTernary: true }] },
    // These scripts share one scope, so what one declares another uses.
    overrides: [{ files: ['public/*.js'], rules: { 'no-unused-vars': 'off' } }],
  },
});
