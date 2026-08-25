import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { MessageCircle, X, Send, Bot, User, Loader2, Lock, Sparkles } from 'lucide-react'

const WELCOME = {
  id: 'welcome',
  role: 'bot',
  text: "👋 Hi! I'm the **Acme AI Assistant**.\n\nAsk me anything about Acme Enterprise Solutions — our products, policies, HR guidelines, or security requirements.\n\n_Note: I can only answer based on Acme's official knowledge base._",
  grounded: true,
}

function formatText(text) {
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/_(.*?)_/g, '<em>$1</em>')
    .replace(/\n/g, '<br/>')
}

function Message({ msg, isNew }) {
  const isBot = msg.role === 'bot'

  return (
    <motion.div
      initial={isNew ? { opacity: 0, y: 12, scale: 0.97 } : false}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.3, ease: 'easeOut' }}
      className={`flex gap-3 ${isBot ? 'items-start' : 'items-start flex-row-reverse'}`}
    >
      {/* Avatar */}
      <div
        className={`w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 ${
          isBot
            ? 'bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6]'
            : 'bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9]'
        }`}
      >
        {isBot
          ? <Bot className="w-3.5 h-3.5 text-white" />
          : <User className="w-3.5 h-3.5 text-white" />
        }
      </div>

      {/* Bubble */}
      <div
        className={`max-w-[82%] px-4 py-3 rounded-2xl text-sm leading-relaxed ${
          isBot
            ? 'glass border border-white/10 text-white/85 rounded-tl-sm'
            : 'bg-gradient-to-br from-[#00d4ff]/20 to-[#8b5cf6]/20 border border-[#00d4ff]/25 text-white rounded-tr-sm'
        }`}
      >
        {/* Not-grounded badge */}
        {!msg.grounded && msg.role === 'bot' && (
          <div className="flex items-center gap-1.5 text-[#f59e0b] text-xs mb-2 font-semibold">
            <Lock className="w-3 h-3" />
            Outside knowledge base
          </div>
        )}
        <span dangerouslySetInnerHTML={{ __html: formatText(msg.text) }} />
      </div>
    </motion.div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-3 items-start">
      <div className="w-7 h-7 rounded-full bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] flex items-center justify-center flex-shrink-0">
        <Bot className="w-3.5 h-3.5 text-white" />
      </div>
      <div className="glass border border-white/10 px-4 py-3 rounded-2xl rounded-tl-sm">
        <div className="flex gap-1.5 items-center h-4">
          {[0, 1, 2].map(i => (
            <motion.div
              key={i}
              className="w-1.5 h-1.5 rounded-full bg-[#00d4ff]"
              animate={{ y: [0, -5, 0], opacity: [0.4, 1, 0.4] }}
              transition={{ duration: 0.8, delay: i * 0.15, repeat: Infinity }}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

export default function ChatWidget({ open, onToggle }) {
  const [messages, setMessages] = useState([WELCOME])
  const [input,    setInput]    = useState('')
  const [loading,  setLoading]  = useState(false)
  const [newIds,   setNewIds]   = useState(new Set(['welcome']))
  const bottomRef  = useRef(null)
  const inputRef   = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 300)
  }, [open])

  async function sendMessage() {
    const q = input.trim()
    if (!q || loading) return

    const userMsg = { id: Date.now(), role: 'user', text: q, grounded: true }
    setMessages(prev => [...prev, userMsg])
    setNewIds(s => new Set([...s, userMsg.id]))
    setInput('')
    setLoading(true)

    try {
      const res = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: q,
          history: messages.map(m => ({ role: m.role, text: m.text }))
        }),
      })
      const data = await res.json()
      const botMsg = {
        id: Date.now() + 1,
        role: 'bot',
        text: data.answer,
        grounded: data.grounded,
      }
      setMessages(prev => [...prev, botMsg])
      setNewIds(s => new Set([...s, botMsg.id]))
    } catch {
      const errMsg = {
        id: Date.now() + 1,
        role: 'bot',
        text: 'Unable to reach the AI server. Please make sure the backend is running.',
        grounded: false,
      }
      setMessages(prev => [...prev, errMsg])
      setNewIds(s => new Set([...s, errMsg.id]))
    } finally {
      setLoading(false)
    }
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage() }
  }

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end gap-3">
      {/* Chat panel */}
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, scale: 0.92, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.92, y: 20 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="w-[360px] max-w-[calc(100vw-3rem)] glass-strong border border-white/12 rounded-3xl overflow-hidden"
            style={{ boxShadow: '0 25px 80px rgba(0,0,0,0.6), 0 0 40px rgba(0,212,255,0.08)' }}
          >
            {/* Header */}
            <div className="flex items-center gap-3 px-5 py-4 border-b border-white/08"
              style={{ background: 'linear-gradient(135deg, rgba(0,212,255,0.08), rgba(139,92,246,0.08))' }}>
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] flex items-center justify-center">
                <Sparkles className="w-4.5 h-4.5 text-white w-[18px] h-[18px]" />
              </div>
              <div className="flex-1">
                <p className="text-white font-semibold text-sm">Acme AI Assistant</p>
                <div className="flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  <p className="text-white/40 text-xs">Powered by company.txt</p>
                </div>
              </div>
              <button onClick={onToggle} className="text-white/40 hover:text-white transition-colors p-1">
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Messages */}
            <div
              className="chat-bubble flex flex-col gap-4 px-4 py-5 overflow-y-auto"
              style={{ height: '340px' }}
            >
              {messages.map(msg => (
                <Message key={msg.id} msg={msg} isNew={newIds.has(msg.id)} />
              ))}
              {loading && <TypingIndicator />}
              <div ref={bottomRef} />
            </div>

            {/* Input */}
            <div className="px-4 py-3 border-t border-white/08 flex gap-2 items-end">
              <textarea
                ref={inputRef}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                placeholder="Ask about Acme ES…"
                rows={1}
                className="flex-1 bg-white/06 border border-white/12 rounded-xl px-4 py-2.5 text-sm text-white placeholder-white/30 resize-none focus:outline-none focus:border-[#00d4ff]/40 transition-colors leading-relaxed"
                style={{ maxHeight: '100px', overflowY: 'auto' }}
              />
              <button
                onClick={sendMessage}
                disabled={!input.trim() || loading}
                className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 transition-all duration-200 ${
                  input.trim() && !loading
                    ? 'bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] hover:scale-105 btn-glow'
                    : 'bg-white/08 cursor-not-allowed'
                }`}
              >
                {loading
                  ? <Loader2 className="w-4 h-4 text-white animate-spin" />
                  : <Send className="w-4 h-4 text-white" />
                }
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating toggle button */}
      <motion.button
        onClick={onToggle}
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.95 }}
        className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] flex items-center justify-center btn-glow relative"
        style={{ boxShadow: '0 8px 32px rgba(0,212,255,0.35)' }}
      >
        <AnimatePresence mode="wait">
          {open
            ? <motion.div key="x"
                initial={{ rotate: -90, opacity: 0 }}
                animate={{ rotate: 0, opacity: 1 }}
                exit={{ rotate: 90, opacity: 0 }}
                transition={{ duration: 0.2 }}>
                <X className="w-6 h-6 text-white" />
              </motion.div>
            : <motion.div key="chat"
                initial={{ rotate: 90, opacity: 0 }}
                animate={{ rotate: 0, opacity: 1 }}
                exit={{ rotate: -90, opacity: 0 }}
                transition={{ duration: 0.2 }}>
                <MessageCircle className="w-6 h-6 text-white" />
              </motion.div>
          }
        </AnimatePresence>
        {/* Pulse ring */}
        {!open && (
          <span className="absolute inset-0 rounded-2xl animate-ping opacity-25 bg-[#00d4ff]" />
        )}
      </motion.button>
    </div>
  )
}
