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
const GENERIC_ERROR_TEXT =
  '[!] Something went wrong while getting the answer. Try again. If it keeps failing, restart the app.'
const FAKE_BANNER = 'Test mode: fake agent'
const INPUT_PLACEHOLDER = 'Ask about class times, terms, or study hours...'
const THINKING_TEXT = 'Assistant is thinking...'

function MessageBubble({ message }) {
  const isUser = message.role === 'user'
  const label = isUser ? 'You' : 'Assistant'
  const bubbleClass = `bubble ${isUser ? 'user' : 'assistant'}${
    message.kind === 'error' ? ' error' : ''
  }`
  const tools = Array.isArray(message.tools) ? message.tools : []
  return (
    <div
      className={bubbleClass}
      role={message.kind === 'error' ? 'alert' : undefined}
    >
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
      <div className="msg-text">{message.text}</div>
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [threadId, setThreadId] = useState(() => newThreadId())
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [fakeMode, setFakeMode] = useState(false)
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

  const sendMessage = async (rawText) => {
    const text = rawText.trim()
    if (!text || busyRef.current) return

    const generation = generationRef.current
    const currentThreadId = threadId
    busyRef.current = true
    setBusy(true)
    setInput('')
    setMessages((prev) => [
      ...prev,
      { role: 'user', kind: 'text', text, tools: [], plan: null },
    ])

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ thread_id: currentThreadId, message: text }),
      })
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`)
      }
      const data = await response.json()
      if (generation !== generationRef.current) return
      const reply = String(data.reply || '').trim() || EMPTY_REPLY_TEXT
      const tools = Array.isArray(data.tools) ? data.tools : []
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
    } catch {
      if (generation !== generationRef.current) return
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          kind: 'error',
          text: GENERIC_ERROR_TEXT,
          tools: [],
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

  const handleNewChat = () => {
    generationRef.current += 1
    busyRef.current = false
    setBusy(false)
    setMessages([])
    setThreadId(newThreadId())
    setInput('')
    inputRef.current?.focus()
  }

  const hasMessages = messages.length > 0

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
        {!hasMessages ? (
          <section className="empty-state">
            <p className="welcome">{WELCOME_TEXT}</p>
            <div className="prompt-chips">
              {EXAMPLE_PROMPTS.map((prompt, index) => (
                <button
                  key={index}
                  type="button"
                  className="prompt-chip"
                  onClick={() => sendMessage(prompt)}
                  disabled={busy}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </section>
        ) : (
          <section className="message-list" aria-label="Messages">
            {messages.map((message, index) => (
              <MessageBubble key={index} message={message} />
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
            disabled={busy}
          />
          <button
            type="submit"
            className="send-btn"
            aria-label="Send message"
            title="Send message"
            disabled={busy || !input.trim()}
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
