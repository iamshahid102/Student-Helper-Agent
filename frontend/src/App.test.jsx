import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

function jsonResponse(data) {
  return Promise.resolve({
    ok: true,
    status: 200,
    json: async () => data,
  })
}

function installFetch({ fakeMode = true, chat } = {}) {
  const calls = []
  const handler =
    chat ||
    ((body) => ({
      reply: `This is a test reply from the fake agent. You said: ${body.message}`,
      tools: [],
    }))
  const fetchMock = vi.fn((url, options = {}) => {
    const target = String(url)
    if (target.endsWith('/api/health')) {
      return jsonResponse({ status: 'ok', fake_mode: fakeMode })
    }
    if (target.endsWith('/api/chat')) {
      const body = JSON.parse(options.body)
      calls.push(body)
      return Promise.resolve(handler(body)).then((data) => ({
        ok: true,
        status: 200,
        json: async () => data,
      }))
    }
    return Promise.reject(new Error(`Unexpected fetch: ${target}`))
  })
  vi.stubGlobal('fetch', fetchMock)
  return { fetchMock, calls }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('Student Helper UI', () => {
  it('shows the test banner only in fake mode', async () => {
    installFetch({ fakeMode: true })
    const first = render(<App />)
    expect(await screen.findByText('Test mode: fake agent')).toBeInTheDocument()
    first.unmount()

    installFetch({ fakeMode: false })
    render(<App />)
    await waitFor(() => {
      expect(screen.queryByText('Test mode: fake agent')).not.toBeInTheDocument()
    })
  })

  it('shows the empty state with 4 chips and disabled header buttons', async () => {
    installFetch()
    render(<App />)
    await screen.findByText('Test mode: fake agent')

    expect(
      screen.getByRole('heading', { level: 1, name: 'Student Helper' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Hi! I am your study helper/)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'When is the Python class?' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'What is a tool?' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', {
        name: 'I have 5 topics, 1.5 hours each. How much time do I need?',
      }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', {
        name: 'Make a study plan for LangChain basics, 1 hour per topic',
      }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New chat' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Study plan' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Send message' })).toBeInTheDocument()
    const input = screen.getByRole('textbox', { name: 'Message' })
    expect(input).toBeEnabled()
    expect(input).toHaveFocus()
  })

  it('sends a message and shows the reply', async () => {
    const { calls } = installFetch()
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Hello there{enter}')

    expect(
      await screen.findByText(/This is a test reply from the fake agent/),
    ).toBeInTheDocument()
    expect(screen.getByText('You')).toBeInTheDocument()
    expect(screen.getByText('Assistant')).toBeInTheDocument()
    expect(calls).toHaveLength(1)
    expect(calls[0].message).toBe('Hello there')
    expect(calls[0].thread_id).toMatch(/^web-[0-9a-f-]{36}$/)
    expect(
      screen.queryByRole('button', { name: 'When is the Python class?' }),
    ).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New chat' })).toBeEnabled()
    expect(input).toHaveValue('')
    expect(input).toBeEnabled()
  })

  it('does not send whitespace-only input', async () => {
    const { calls } = installFetch()
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, '   {enter}')

    expect(calls).toHaveLength(0)
    expect(screen.queryByText('You')).not.toBeInTheDocument()
  })

  it('sends a chip prompt and shows a tool chip', async () => {
    installFetch({
      chat: () => ({
        reply: 'A tool is a function the model can call.',
        tools: ['Looked up a term'],
      }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'What is a tool?' }))

    expect(
      await screen.findByText('A tool is a function the model can call.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Looked up a term')).toBeInTheDocument()
    expect(screen.queryByText('define_term')).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'What is a tool?' }),
    ).not.toBeInTheDocument()
  })

  it('keeps memory in one chat and resets on New chat', async () => {
    const names = new Map()
    const { calls } = installFetch({
      chat: (body) => {
        const lower = body.message.toLowerCase()
        const match = body.message.match(
          /(?:i'?m|i am|my name is)\s+([A-Za-z]+)/i,
        )
        if (match) {
          names.set(body.thread_id, match[1].replace(/[.,!?]+$/, ''))
        }
        if (lower.includes('langchain class')) {
          return {
            reply: 'The LangChain class is on Sat, 3-6 PM.',
            tools: ['Checked class schedule'],
          }
        }
        if (lower.includes('my name')) {
          const name = names.get(body.thread_id)
          return {
            reply: name
              ? `Your name is ${name}.`
              : 'I do not know your name yet.',
            tools: [],
          }
        }
        return { reply: 'ok', tools: [] }
      },
    })
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, "Hi, I'm Ali. When is the LangChain class?{enter}")
    expect(
      await screen.findByText('The LangChain class is on Sat, 3-6 PM.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Checked class schedule')).toBeInTheDocument()

    await user.type(input, "What's my name?{enter}")
    expect(await screen.findByText('Your name is Ali.')).toBeInTheDocument()
    expect(calls[0].thread_id).toBe(calls[1].thread_id)
    const oldThread = calls[0].thread_id

    await user.click(screen.getByRole('button', { name: 'New chat' }))
    expect(screen.queryByText('Your name is Ali.')).not.toBeInTheDocument()
    expect(screen.getByText(/Hi! I am your study helper/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New chat' })).toBeDisabled()
    expect(input).toHaveFocus()

    await user.type(input, "What's my name?{enter}")
    expect(
      await screen.findByText('I do not know your name yet.'),
    ).toBeInTheDocument()
    expect(calls[2].thread_id).not.toBe(oldThread)
  })

  it('shows the thinking indicator and disables input while waiting', async () => {
    let resolveChat
    const pending = new Promise((resolve) => {
      resolveChat = resolve
    })
    installFetch({ chat: () => pending })
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Hello{enter}')

    expect(screen.getByText('Assistant is thinking...')).toBeInTheDocument()
    expect(input).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Send message' })).toBeDisabled()

    resolveChat({ reply: 'Done.', tools: [] })
    expect(await screen.findByText('Done.')).toBeInTheDocument()
    expect(screen.queryByText('Assistant is thinking...')).not.toBeInTheDocument()
    expect(input).toBeEnabled()
  })
})
