// @vitest-environment node

import { describe, expect, it } from 'vitest'

import config from '../../vite.config'

describe('Vite development server', () => {
  it('proxies API calls to FastAPI for same-origin local development', () => {
    expect(config.server?.proxy).toMatchObject({
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    })
  })
})
