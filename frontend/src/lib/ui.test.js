import { describe, expect, it } from 'vitest'
import { newThreadId } from './ui.js'

describe('newThreadId', () => {
  it('creates unique web uuid ids', () => {
    const first = newThreadId()
    const second = newThreadId()
    expect(first).toMatch(/^web-[0-9a-f-]{36}$/)
    expect(second).toMatch(/^web-[0-9a-f-]{36}$/)
    expect(first).not.toBe(second)
  })
})
