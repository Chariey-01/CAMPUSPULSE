import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from './context/AuthContext'
import App from './App'
import { validateImageFile } from './services/uploadService'

function mockFetch() {
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const href = String(url)
      if (href.includes('/api/places')) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            items: [],
            page: 1,
            per_page: 10,
            total: 0,
            total_pages: 0,
            has_next: false,
            has_prev: false,
          }),
        })
      }
      if (href.includes('/api/categories')) {
        return Promise.resolve({ ok: true, json: async () => [] })
      }
      return Promise.resolve({ ok: true, json: async () => ({}) })
    }),
  )
}

describe('CampusPulse frontend smoke', () => {
  beforeEach(() => {
    localStorage.clear()
    mockFetch()
  })

  it('renders the brand and login link for a signed-out visitor', async () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('CampusPulse')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /login/i })).toBeInTheDocument()
  })

  it('rejects non-image uploads before calling Cloudinary', () => {
    const file = new File(['not-an-image'], 'notes.pdf', { type: 'application/pdf' })
    expect(() => validateImageFile(file)).toThrow(/JPEG, PNG, WebP, and GIF/)
  })
})
