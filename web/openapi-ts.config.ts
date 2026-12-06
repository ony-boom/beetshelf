import { defineConfig } from '@hey-api/openapi-ts'

// openapi.json comes from `beetshelf openapi`; run `just gen` after API changes.
export default defineConfig({
  input: './openapi.json',
  output: 'src/client',
  plugins: ['@hey-api/client-fetch', '@tanstack/react-query'],
})
