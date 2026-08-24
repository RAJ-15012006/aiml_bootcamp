import { useRef, useState } from 'react'
import { motion, useInView } from 'framer-motion'
import { Activity, Shield, Brain, ArrowRight, Zap, Lock, BarChart3 } from 'lucide-react'

const products = [
  {
    id: 'datapulse',
    icon: Activity,
    accentIcon: BarChart3,
    name: 'Acme DataPulse',
    tagline: 'Real-Time Intelligence',
    description:
      'A high-throughput data streaming platform built for real-time anomaly detection across enterprise-scale pipelines.',
    features: ['Anomaly Detection', 'High Throughput', 'Live Dashboards', 'Auto-scaling'],
    color: '#00d4ff',
    gradient: 'from-[#00d4ff]/20 to-[#0ea5e9]/5',
    border: 'border-[#00d4ff]/20',
    glow: 'rgba(0,212,255,0.15)',
  },
  {
    id: 'shieldx',
    icon: Shield,
    accentIcon: Lock,
    name: 'Acme ShieldX',
    tagline: 'Security Orchestration',
    description:
      'Enterprise SOAR platform automating threat detection, incident response, and compliance across your entire security stack.',
    features: ['SOAR Automation', 'MFA Enforcement', 'Threat Intel', 'Compliance'],
    color: '#8b5cf6',
    gradient: 'from-[#8b5cf6]/20 to-[#7c3aed]/5',
    border: 'border-[#8b5cf6]/20',
    glow: 'rgba(139,92,246,0.15)',
  },
  {
    id: 'aistudio',
    icon: Brain,
    accentIcon: Zap,
    name: 'Acme AI Studio',
    tagline: 'Low-Code AI Platform',
    description:
      'Deploy custom RAG pipelines and LLM agents without code. Build enterprise AI apps in days, not months.',
    features: ['RAG Pipelines', 'LLM Agents', 'Low-Code Builder', 'Enterprise Ready'],
    color: '#06ffd4',
    gradient: 'from-[#06ffd4]/20 to-[#06b6d4]/5',
    border: 'border-[#06ffd4]/20',
    glow: 'rgba(6,255,212,0.15)',
  },
]

/* ── 3D Tilt Card ──────────────────────────────── */
function ProductCard({ product, index }) {
  const cardRef = useRef(null)
  const ref     = useRef(null)
  const inView  = useInView(ref, { once: true, margin: '-80px' })

  const [tilt, setTilt] = useState({ x: 0, y: 0 })
  const [hovered, setHovered] = useState(false)

  const Icon        = product.icon
  const AccentIcon  = product.accentIcon

  function onMouseMove(e) {
    const rect = cardRef.current.getBoundingClientRect()
    const cx = rect.left + rect.width  / 2
    const cy = rect.top  + rect.height / 2
    const dx = (e.clientX - cx) / (rect.width  / 2)
    const dy = (e.clientY - cy) / (rect.height / 2)
    setTilt({ x: -dy * 12, y: dx * 12 })
  }

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 60 }}
      animate={inView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.7, delay: index * 0.15, ease: 'easeOut' }}
    >
      <motion.div
        ref={cardRef}
        className={`relative glass rounded-2xl p-8 cursor-pointer border ${product.border} overflow-hidden group`}
        style={{
          transformStyle: 'preserve-3d',
          transform: hovered
            ? `perspective(800px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg) scale(1.02)`
            : 'perspective(800px) rotateX(0) rotateY(0) scale(1)',
          transition: hovered ? 'transform 0.1s ease' : 'transform 0.4s ease',
          boxShadow: hovered ? `0 25px 60px ${product.glow}` : `0 8px 32px ${product.glow}`,
        }}
        onMouseMove={onMouseMove}
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => { setHovered(false); setTilt({ x: 0, y: 0 }) }}
      >
        {/* Background gradient blob */}
        <div
          className={`absolute inset-0 bg-gradient-to-br ${product.gradient} opacity-0 group-hover:opacity-100 transition-opacity duration-500 rounded-2xl`}
        />

        {/* Shimmer border on hover */}
        <div
          className="absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"
          style={{ boxShadow: `inset 0 0 0 1px ${product.color}40` }}
        />

        <div className="relative z-10">
          {/* Icon row */}
          <div className="flex items-start justify-between mb-6">
            <div
              className="w-14 h-14 rounded-2xl flex items-center justify-center"
              style={{ background: `${product.color}18`, border: `1px solid ${product.color}30` }}
            >
              <Icon className="w-7 h-7" style={{ color: product.color }} strokeWidth={1.8} />
            </div>
            <div className="w-8 h-8 rounded-lg flex items-center justify-center opacity-30 group-hover:opacity-70 transition-opacity"
              style={{ background: `${product.color}15` }}>
              <AccentIcon className="w-4 h-4" style={{ color: product.color }} />
            </div>
          </div>

          {/* Tag */}
          <p className="text-xs font-semibold tracking-widest uppercase mb-2"
            style={{ color: product.color }}>
            {product.tagline}
          </p>

          {/* Name */}
          <h3 className="text-xl font-bold text-white mb-3">{product.name}</h3>

          {/* Description */}
          <p className="text-white/55 text-sm leading-relaxed mb-6">{product.description}</p>

          {/* Feature tags */}
          <div className="flex flex-wrap gap-2 mb-6">
            {product.features.map(f => (
              <span
                key={f}
                className="text-xs px-3 py-1 rounded-full font-medium"
                style={{
                  background: `${product.color}12`,
                  color: `${product.color}`,
                  border: `1px solid ${product.color}25`,
                }}
              >
                {f}
              </span>
            ))}
          </div>

          {/* CTA */}
          <button
            className="flex items-center gap-2 text-sm font-semibold group/btn"
            style={{ color: product.color }}
          >
            Learn more
            <ArrowRight className="w-4 h-4 group-hover/btn:translate-x-1 transition-transform" />
          </button>
        </div>
      </motion.div>
    </motion.div>
  )
}

/* ── Products Section ──────────────────────────── */
export default function ProductsSection() {
  const ref    = useRef(null)
  const inView = useInView(ref, { once: true, margin: '-100px' })

  return (
    <section className="py-24 px-6 max-w-7xl mx-auto">
      {/* Heading */}
      <motion.div
        ref={ref}
        className="text-center mb-16"
        initial={{ opacity: 0, y: 40 }}
        animate={inView ? { opacity: 1, y: 0 } : {}}
        transition={{ duration: 0.7 }}
      >
        <p className="text-xs font-bold tracking-widest uppercase text-[#00d4ff] mb-4">
          Core Platform
        </p>
        <h2 className="text-4xl md:text-5xl font-bold text-white mb-5">
          Our <span className="gradient-text">Products</span>
        </h2>
        <p className="text-white/50 text-lg max-w-2xl mx-auto leading-relaxed">
          Three enterprise-grade platforms — each solving a critical business problem
          with AI-native architecture.
        </p>
      </motion.div>

      {/* Cards grid */}
      <div className="grid md:grid-cols-3 gap-6">
        {products.map((product, i) => (
          <ProductCard key={product.id} product={product} index={i} />
        ))}
      </div>
    </section>
  )
}
