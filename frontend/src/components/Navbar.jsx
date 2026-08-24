import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Zap, MessageCircle, Menu, X } from 'lucide-react'

const navLinks = [
  { label: 'Products', href: '#products' },
  { label: 'About',    href: '#about'    },
  { label: 'Policy',   href: '#policy'   },
  { label: 'Contact',  href: '#contact'  },
]

export default function Navbar({ onChatOpen }) {
  const [scrolled,     setScrolled]     = useState(false)
  const [mobileOpen,   setMobileOpen]   = useState(false)

  useEffect(() => {
    const handler = () => setScrolled(window.scrollY > 40)
    window.addEventListener('scroll', handler)
    return () => window.removeEventListener('scroll', handler)
  }, [])

  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-all duration-500 ${
        scrolled
          ? 'glass-strong border-b border-white/10 py-3'
          : 'py-5'
      }`}
    >
      <nav className="max-w-7xl mx-auto px-6 flex items-center justify-between">
        {/* Logo */}
        <a href="#home" className="flex items-center gap-2 group">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" strokeWidth={2.5} />
          </div>
          <span className="font-bold text-lg tracking-tight">
            <span className="text-white">Acme</span>
            <span className="gradient-text-blue"> ES</span>
          </span>
        </a>

        {/* Desktop links */}
        <ul className="hidden md:flex items-center gap-8">
          {navLinks.map(({ label, href }) => (
            <li key={label}>
              <a
                href={href}
                className="text-sm text-white/60 hover:text-white transition-colors duration-200 font-medium tracking-wide"
              >
                {label}
              </a>
            </li>
          ))}
        </ul>

        {/* Right side */}
        <div className="flex items-center gap-3">
          {/* AI Chat button */}
          <button
            onClick={onChatOpen}
            className="btn-glow hidden sm:flex items-center gap-2 bg-gradient-to-r from-[#00d4ff] to-[#8b5cf6] text-white text-sm font-semibold px-5 py-2.5 rounded-xl hover:scale-105 transition-transform"
          >
            <MessageCircle className="w-4 h-4" />
            Ask AI
          </button>

          {/* Mobile menu toggle */}
          <button
            className="md:hidden text-white/70 hover:text-white"
            onClick={() => setMobileOpen(o => !o)}
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </nav>

      {/* Mobile menu */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="md:hidden glass-strong border-t border-white/10 px-6 py-4 flex flex-col gap-4"
          >
            {navLinks.map(({ label, href }) => (
              <a
                key={label}
                href={href}
                onClick={() => setMobileOpen(false)}
                className="text-white/70 hover:text-white text-sm font-medium py-1"
              >
                {label}
              </a>
            ))}
            <button
              onClick={() => { setMobileOpen(false); onChatOpen() }}
              className="flex items-center gap-2 text-[#00d4ff] text-sm font-semibold py-1"
            >
              <MessageCircle className="w-4 h-4" /> Ask AI Assistant
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  )
}
