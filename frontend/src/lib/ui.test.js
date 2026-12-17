import { describe, expect, it } from 'vitest'
import { formatHours, newThreadId } from './ui.js'

describe('newThreadId', () => {
  it('creates unique web uuid ids', () => {
    const first = newThreadId()
    const second = newThreadId()
    expect(first).toMatch(/^web-[0-9a-f-]{36}$/)
    expect(second).toMatch(/^web-[0-9a-f-]{36}$/)
    expect(first).not.toBe(second)
  })
})

describe('formatHours', () => {
  it('shows up to 2 decimals with trailing zeros trimmed', () => {
    expect(formatHours(3.0)).toBe('3')
    expect(formatHours(1.5)).toBe('1.5')
    expect(formatHours(7.5)).toBe('7.5')
    expect(formatHours(0)).toBe('0')
    expect(formatHours(null)).toBe('0')
  })
})
