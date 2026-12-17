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

const DEFAULT_PLAN = {
  topics: ['What is an agent?', 'Tools in LangChain'],
  hours_per_topic: 1,
  total_hours: 2,
  tip: 'Start with one small tool, then add more.',
}

function installFetch({ fakeMode = true, setupError = null, chat, plan } = {}) {
  const calls = []
  const planCalls = []
  const handler =
    chat ||
    ((body) => ({
      reply: `This is a test reply from the fake agent. You said: ${body.message}`,
      tools: [],
    }))
  const planHandler = plan || (() => ({ plan: DEFAULT_PLAN }))
  const fetchMock = vi.fn((url, options = {}) => {
    const target = String(url)
    if (target.endsWith('/api/health')) {
      return jsonResponse({
        status: 'ok',
        fake_mode: fakeMode,
        setup_error: setupError,
      })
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
    if (target.endsWith('/api/plan')) {
      const body = JSON.parse(options.body)
      planCalls.push(body)
      return Promise.resolve(planHandler(body)).then((data) => ({
        ok: true,
        status: 200,
        json: async () => data,
      }))
    }
    return Promise.reject(new Error(`Unexpected fetch: ${target}`))
  })
  vi.stubGlobal('fetch', fetchMock)
  return { fetchMock, calls, planCalls }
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
    expect(screen.getByRole('button', { name: 'Study plan' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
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

  it('shows the setup panel and disables chat when the key is missing', async () => {
    installFetch({
      fakeMode: false,
      setupError:
        'GOOGLE_API_KEY is not set. Copy .env.example to .env and add your key.',
    })
    render(<App />)

    expect(
      await screen.findByText(/\[!\] GOOGLE_API_KEY is not set/),
    ).toBeInTheDocument()
    expect(screen.getByText('Then restart the app.')).toBeInTheDocument()
    expect(screen.getByText('Setup needed')).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Message' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Send message' })).toBeDisabled()
    expect(
      screen.queryByText(/Hi! I am your study helper/),
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'When is the Python class?' }),
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Try again' }),
    ).not.toBeInTheDocument()
  })

  it('shows a fixed invalid key error without Try again', async () => {
    installFetch({
      chat: () => ({
        error: 'invalid_key',
        message:
          'The API key looks invalid. Check the key in your .env file and restart the app.',
        retryable: false,
        count_before: 0,
      }),
    })
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Hello{enter}')

    expect(
      await screen.findByText(/\[!\] The API key looks invalid/),
    ).toBeInTheDocument()
    expect(screen.getByRole('alert')).toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Try again' }),
    ).not.toBeInTheDocument()
    expect(screen.getAllByText('You')).toHaveLength(1)
    expect(input).toBeEnabled()
  })

  it('shows a network error and retries without a duplicate user bubble', async () => {
    let attempt = 0
    const { calls } = installFetch({
      chat: () => {
        attempt += 1
        if (attempt === 1) {
          return {
            error: 'network',
            message:
              'I cannot reach the AI service. Check your internet connection and try again.',
            retryable: true,
            count_before: 0,
          }
        }
        return {
          reply: 'A tool is a function the model can call.',
          tools: ['Looked up a term'],
        }
      },
    })
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'What is a tool?{enter}')

    expect(
      await screen.findByText(/\[!\] I cannot reach the AI service/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Try again' }),
    ).toBeInTheDocument()
    expect(screen.getAllByText('You')).toHaveLength(1)

    await user.click(screen.getByRole('button', { name: 'Try again' }))

    expect(
      await screen.findByText('A tool is a function the model can call.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Looked up a term')).toBeInTheDocument()
    expect(
      screen.queryByText(/I cannot reach the AI service/),
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Try again' }),
    ).not.toBeInTheDocument()
    expect(screen.getAllByText('You')).toHaveLength(1)
    expect(calls).toHaveLength(2)
    expect(calls[1].retry).toBe(true)
    expect(calls[1].count_before).toBe(0)
    expect(calls[1].thread_id).toBe(calls[0].thread_id)
    expect(input).toBeEnabled()
  })

  it('keeps one error bubble when retry fails again', async () => {
    let attempt = 0
    installFetch({
      chat: () => {
        attempt += 1
        if (attempt === 1) {
          return {
            error: 'network',
            message:
              'I cannot reach the AI service. Check your internet connection and try again.',
            retryable: true,
            count_before: 0,
          }
        }
        return {
          error: 'rate_limit',
          message:
            'The AI service is busy right now (rate limit). Wait a few seconds and try again.',
          retryable: true,
          count_before: 0,
        }
      },
    })
    const user = userEvent.setup()
    render(<App />)

    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Hello{enter}')
    expect(
      await screen.findByText(/\[!\] I cannot reach the AI service/),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Try again' }))

    expect(
      await screen.findByText(/\[!\] The AI service is busy/),
    ).toBeInTheDocument()
    expect(
      screen.queryByText(/I cannot reach the AI service/),
    ).not.toBeInTheDocument()
    expect(screen.getAllByRole('alert')).toHaveLength(1)
    expect(screen.getAllByText('You')).toHaveLength(1)
    expect(
      screen.getByRole('button', { name: 'Try again' }),
    ).toBeInTheDocument()
  })

  it('toggles plan mode and changes the placeholder', async () => {
    installFetch()
    const user = userEvent.setup()
    render(<App />)

    const toggle = screen.getByRole('button', { name: 'Study plan' })
    const input = screen.getByRole('textbox', { name: 'Message' })
    expect(toggle).toHaveAttribute('aria-pressed', 'false')
    expect(input).toHaveAttribute(
      'placeholder',
      'Ask about class times, terms, or study hours...',
    )

    await user.click(toggle)

    expect(toggle).toHaveAttribute('aria-pressed', 'true')
    expect(toggle).toHaveTextContent('ON')
    expect(input).toHaveAttribute(
      'placeholder',
      "Describe your plan, e.g. 'Plan LangChain basics, 1 hour per topic'",
    )
  })

  it('shows a study plan card and turns plan mode off', async () => {
    const { calls, planCalls } = installFetch({
      plan: () => ({ plan: DEFAULT_PLAN }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Study plan' }))
    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Plan LangChain basics, 1 hour per topic{enter}')

    expect(
      await screen.findByRole('heading', { level: 2, name: 'Study plan' }),
    ).toBeInTheDocument()
    expect(screen.getByText('What is an agent?')).toBeInTheDocument()
    expect(screen.getByText('Tools in LangChain')).toBeInTheDocument()
    expect(
      screen.getByText('Hours per topic:').parentElement,
    ).toHaveTextContent('1')
    expect(screen.getByText('Total hours:').parentElement).toHaveTextContent('2')
    expect(screen.getByText('Tip:').parentElement).toHaveTextContent(
      'Start with one small tool, then add more.',
    )
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
    expect(input).toHaveAttribute(
      'placeholder',
      'Ask about class times, terms, or study hours...',
    )
    expect(input).toBeEnabled()
    expect(planCalls).toHaveLength(1)
    expect(planCalls[0].message).toBe(
      'Plan LangChain basics, 1 hour per topic',
    )
    expect(calls).toHaveLength(0)
  })

  it('turns plan mode on and sends chip 4 to the planner', async () => {
    const { calls, planCalls } = installFetch({
      plan: () => ({ plan: DEFAULT_PLAN }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(
      screen.getByRole('button', {
        name: 'Make a study plan for LangChain basics, 1 hour per topic',
      }),
    )

    expect(
      await screen.findByRole('heading', { level: 2, name: 'Study plan' }),
    ).toBeInTheDocument()
    expect(planCalls).toHaveLength(1)
    expect(planCalls[0].message).toBe(
      'Make a study plan for LangChain basics, 1 hour per topic',
    )
    expect(calls).toHaveLength(0)
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
  })

  it('keeps plan mode on after plan failure with no Try again', async () => {
    installFetch({
      plan: () => ({
        error: 'plan_failure',
        message:
          'I could not make a plan from that request. Try naming the topics and hours per topic.',
        retryable: false,
      }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Study plan' }))
    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Make a plan{enter}')

    expect(
      await screen.findByText(/\[!\] I could not make a plan/),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    expect(
      screen.queryByRole('button', { name: 'Try again' }),
    ).not.toBeInTheDocument()
    expect(input).toBeEnabled()
  })

  it('retries a rate-limited plan with the same text', async () => {
    let attempt = 0
    const { planCalls } = installFetch({
      plan: () => {
        attempt += 1
        if (attempt === 1) {
          return {
            error: 'rate_limit',
            message:
              'The AI service is busy right now (rate limit). Wait a few seconds and try again.',
            retryable: true,
          }
        }
        return { plan: DEFAULT_PLAN }
      },
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Study plan' }))
    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Plan LangChain basics{enter}')

    expect(
      await screen.findByText(/\[!\] The AI service is busy/),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )

    await user.click(screen.getByRole('button', { name: 'Try again' }))

    expect(
      await screen.findByRole('heading', { level: 2, name: 'Study plan' }),
    ).toBeInTheDocument()
    expect(planCalls).toHaveLength(2)
    expect(planCalls[0].message).toBe('Plan LangChain basics')
    expect(planCalls[1].message).toBe('Plan LangChain basics')
    expect(screen.getAllByText('You')).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Study plan' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
  })

  it('shows the empty topics message on a plan card', async () => {
    installFetch({
      plan: () => ({
        plan: {
          topics: [],
          hours_per_topic: 0,
          total_hours: 0,
          tip: 'Add topics.',
        },
      }),
    })
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Study plan' }))
    const input = screen.getByRole('textbox', { name: 'Message' })
    await user.type(input, 'Make a plan{enter}')

    expect(
      await screen.findByText(
        'No topics were suggested. Try naming the topics.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Hours per topic:').parentElement).toHaveTextContent(
      '0',
    )
  })
})
