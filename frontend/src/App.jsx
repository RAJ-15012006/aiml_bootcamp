import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import Navbar from './components/Navbar'
import HeroScene from './components/HeroScene'
import ProductsSection from './components/ProductsSection'
import AboutSection from './components/AboutSection'
import PolicySection from './components/PolicySection'
import ChatWidget from './components/ChatWidget'
import Footer from './components/Footer'

export default function App() {
  const [chatOpen, setChatOpen] = useState(false)

  return (
    <div className="relative min-h-screen bg-[#050510] noise">
      {/* Fixed Navbar */}
      <Navbar onChatOpen={() => setChatOpen(true)} />

      {/* Hero — fullscreen 3D scene */}
      <section id="home">
        <HeroScene />
      </section>

      {/* Section divider */}
      <div className="section-divider" />

      {/* Products */}
      <section id="products">
        <ProductsSection />
      </section>

      <div className="section-divider" />

      {/* About */}
      <section id="about">
        <AboutSection />
      </section>

      <div className="section-divider" />

      {/* Policies */}
      <section id="policy">
        <PolicySection />
      </section>

      <div className="section-divider" />

      {/* Footer */}
      <Footer />

      {/* Floating AI Chat Widget */}
      <ChatWidget open={chatOpen} onToggle={() => setChatOpen(o => !o)} />
    </div>
  )
}
