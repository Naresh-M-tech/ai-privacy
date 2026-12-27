import { describe, expect, it } from 'vitest'
import { NAV_ITEMS } from '../src/layouts/MainLayout'
import { cn } from '../src/utils/cn'

describe('PrivacyScope AI Dashboard', () => {
  it('merges tailwind class names properly', () => {
    expect(cn('px-2', 'px-4', 'text-white')).toBe('px-4 text-white')
  })

  it('exposes all required navigation routes', () => {
    const paths = NAV_ITEMS.map((i) => i.href)
    expect(paths).toContain('/overview')
    expect(paths).toContain('/scans')
    expect(paths).toContain('/apps')
    expect(paths).toContain('/search')
    expect(paths).toContain('/policies')
    expect(paths).toContain('/ai')
    expect(paths).toContain('/trackers')
    expect(paths).toContain('/network')
    expect(paths).toContain('/risk')
    expect(paths).toContain('/compare')
    expect(paths).toContain('/findings')
    expect(paths).toContain('/reports')
    expect(paths).toContain('/settings')
  })
})
