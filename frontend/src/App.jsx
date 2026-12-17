import { useEffect, useRef, useState } from 'react'
import { newThreadId } from './lib/ui.js'

const APP_TITLE = 'Student Helper'
const WELCOME_TEXT =
  'Hi! I am your study helper. Ask me about class times, AI terms, or study hours.'
const EXAMPLE_PROMPTS = [
  'When is the Python class?',
  'What is a tool?',
  'I have 5 topics, 1.5 hours each. How much time do I need?',
  'Make a study plan for LangChain basics, 1 hour per topic',
]
const EMPTY_REPLY_TEXT = 'I did not get an answer. Please try again.'
const ERROR_MESSAGES = {
  invalid_key:
    'The API key looks invalid. Check the key in your .env file and restart the app.',
  model_not_found:
    'The model name was not found. Check MODEL_NAME in your .env file.',
  rate_limit:
    'The AI service is busy right now (rate limit). Wait a few seconds and try again.',
  network:
    'I cannot reach the AI service. Check your internet connection and try again.',
  generic:
    'Something went wrong while getting the answer. Try again. If it keeps failing, restart the app.',
}
const RETRYABLE_ERRORS = new Set(['rate_limit', 'network', 'generic'])
const FAKE_BANNER = 'Test mode: fake agent'
const INPUT_PLACEHOLDER = 'Ask about class times, terms, or study hours...'
const THINKING_TEXT = 'Assistant is thinking...'

function MessageBubble({ message, onRetry, canRetry }) {
  const isUser = message.role === 'user'
  const isError = message.kind === 'error'
  const label = isUser ? 'You' : 'Assistant'
  const bubbleClass = `bubble ${isUser ? 'user' : 'assistant'}${
    isError ? ' error' : ''
  }`
  const tools = Array.isArray(message.tools) ? message.tools : []
  const text = isError ? `[!] ${message.text}` : message.text
  return (
    <div className={bubbleClass} role={isError ? 'alert' : undefined}>
      <div className="msg-label">{label}</div>
      {tools.length > 0 && (
        <div className="chips">
          {tools.map((chip, index) => (
            <span className="chip" key={`${chip}-${index}`}>
              {chip}
            </span>
          ))}
        </div>
      )}
      <div className="msg-text">{text}</div>
      {isError && message.retryable && canRetry && (
        <div className="error-actions">
          <button type="button" className="btn try-again-btn" onClick={onRetry}>
            Try again
          </button>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [threadId, setThreadId] = useState(() => newThreadId())
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [fakeMode, setFakeMode] = useState(false)
  const [setupError, setSetupError] = useState('')
  const [retryState, setRetryState] = useState(null)
  const inputRef = useRef(null)
  const messagesEndRef = useRef(null)
  const busyRef = useRef(false)
  const generationRef = useRef(0)

  useEffect(() => {
    let active = true
    fetch('/api/health')
      .then((response) => (response.ok ? response.json() : null))
      .then((data) => {
        if (active && data) {
          setFakeMode(Boolean(data.fake_mode))
          setSetupError(
            typeof data.setup_error === 'string' ? data.setup_error : '',
          )
        }
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  useEffect(() => {
    const node = messagesEndRef.current
    if (!node?.scrollIntoView) return
    const reduce = window.matchMedia
      ? window.matchMedia('(prefers-reduced-motion: reduce)').matches
      : false
    node.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' })
  }, [messages, busy])

  const runChat = async ({
    text,
    retry = false,
    countBefore = null,
    appendUser = true,
  }) => {
    if (busyRef.current) return
    const generation = generationRef.current
    const currentThreadId = threadId
    busyRef.current = true
    setBusy(true)

    if (appendUser) {
      setInput('')
      setMessages((prev) => [
        ...prev,
        { role: 'user', kind: 'text', text, tools: [], plan: null },
      ])
    } else {
      setMessages((prev) => {
        const last = prev[prev.length - 1]
        if (last && last.kind === 'error') return prev.slice(0, -1)
        return prev
      })
    }

    const showError = (errorClass, message, retryable, nextCountBefore) => {
      setRetryState(
        retryable
          ? { text, countBefore: nextCountBefore, threadId: currentThreadId }
          : null,
      )
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          kind: 'error',
          text: message,
          errorClass,
          retryable,
          tools: [],
          plan: null,
        },
      ])
    }

    try {
      const body = { thread_id: currentThreadId, message: text }
      if (retry) {
        body.retry = true
        if (countBefore !== null && countBefore !== undefined) {
          body.count_before = countBefore
        }
      }

      let response
      try {
        response = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
      } catch {
        if (generation !== generationRef.current) return
        showError('network', ERROR_MESSAGES.network, true, countBefore)
        return
      }

      let data = null
      try {
        data = await response.json()
      } catch {
        data = null
      }
      if (generation !== generationRef.current) return

      if (!response.ok) {
        showError('generic', ERROR_MESSAGES.generic, true, countBefore)
        return
      }

      if (data && data.error) {
        const errorClass = data.error
        const message =
          typeof data.message === 'string' && data.message
            ? data.message
            : ERROR_MESSAGES[errorClass] || ERROR_MESSAGES.generic
        const retryable =
          typeof data.retryable === 'boolean'
            ? data.retryable
            : RETRYABLE_ERRORS.has(errorClass)
        const nextCountBefore =
          typeof data.count_before === 'number'
            ? data.count_before
            : countBefore
        showError(errorClass, message, retryable, nextCountBefore)
        return
      }

      const reply = String(data?.reply || '').trim() || EMPTY_REPLY_TEXT
      const tools = Array.isArray(data?.tools) ? data.tools : []
      setRetryState(null)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          kind: 'text',
          text: reply,
          tools,
          plan: null,
        },
      ])
    } finally {
      if (generation === generationRef.current) {
        busyRef.current = false
        setBusy(false)
        inputRef.current?.focus()
      }
    }
  }

  const sendMessage = (rawText) => {
    const text = rawText.trim()
    if (!text || busyRef.current || setupError) return
    setRetryState(null)
    runChat({ text, appendUser: true })
  }

  const retryLast = () => {
    if (!retryState || busyRef.current || setupError) return
    const { text, countBefore } = retryState
    runChat({ text, retry: true, countBefore, appendUser: false })
  }

  const handleNewChat = () => {
    generationRef.current += 1
    busyRef.current = false
    setBusy(false)
    setMessages([])
    setRetryState(null)
    setThreadId(newThreadId())
    setInput('')
    inputRef.current?.focus()
  }

  const hasMessages = messages.length > 0
  const hasSetupError = Boolean(setupError)

  return (
    <div className="app">
      <header className="app-header">
        {fakeMode && (
          <div className="test-banner" role="status">
            {FAKE_BANNER}
          </div>
        )}
        <div className="header-row">
          <h1>{APP_TITLE}</h1>
          <div className="header-actions">
            <button type="button" className="btn" disabled>
              Study plan
            </button>
            <button
              type="button"
              className="btn"
              onClick={handleNewChat}
              disabled={!hasMessages}
            >
              New chat
            </button>
          </div>
        </div>
      </header>

      <main className="chat-column">
        {hasSetupError ? (
          <section className="setup-panel" role="alert">
            <div className="msg-label">Setup needed</div>
            <div className="msg-text">[!] {setupError}</div>
            <div className="msg-text">Then restart the app.</div>
          </section>
        ) : !hasMessages ? (
          <section className="empty-state">
            <p className="welcome">{WELCOME_TEXT}</p>
            <div className="prompt-chips">
              {EXAMPLE_PROMPTS.map((prompt, index) => (
                <button
                  key={index}
                  type="button"
                  className="prompt-chip"
                  onClick={() => sendMessage(prompt)}
                  disabled={busy || hasSetupError}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </section>
        ) : (
          <section className="message-list" aria-label="Messages">
            {messages.map((message, index) => (
              <MessageBubble
                key={index}
                message={message}
                onRetry={retryLast}
                canRetry={retryState !== null && index === messages.length - 1}
              />
            ))}
            {busy && (
              <div className="thinking" role="status" aria-live="polite">
                {THINKING_TEXT}
              </div>
            )}
            <div ref={messagesEndRef} />
          </section>
        )}
      </main>

      <footer className="input-bar">
        <form
          className="input-form"
          onSubmit={(event) => {
            event.preventDefault()
            sendMessage(input)
          }}
        >
          <input
            ref={inputRef}
            className="chat-input"
            type="text"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder={INPUT_PLACEHOLDER}
            aria-label="Message"
            autoComplete="off"
            disabled={busy || hasSetupError}
          />
          <button
            type="submit"
            className="send-btn"
            aria-label="Send message"
            title="Send message"
            disabled={busy || hasSetupError || !input.trim()}
          >
            <svg
              viewBox="0 0 24 24"
              width="20"
              height="20"
              aria-hidden="true"
              focusable="false"
            >
              <path d="M3 20.5v-6l9-2.5-9-2.5v-6l19 8.5-19 8.5z" />
            </svg>
          </button>
        </form>
      </footer>
    </div>
  )
}
