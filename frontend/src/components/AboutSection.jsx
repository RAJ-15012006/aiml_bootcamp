import { useRef, useState, useEffect } from 'react'
import { motion, useInView } from 'framer-motion'
import { Globe2, Users, Building2, Award, TrendingUp, Cpu } from 'lucide-react'

const stats = [
  { value: 500,  suffix: '+', label: 'Enterprise Clients',   icon: Building2,  color: '#00d4ff' },
  { value: 2018, suffix: '',  label: 'Year Founded',          icon: Award,      color: '#8b5cf6' },
  { value: 3,    suffix: '',  label: 'Sectors Served',        icon: Globe2,     color: '#06ffd4' },
  { value: 99,   suffix: '%', label: 'Platform Uptime',       icon: TrendingUp, color: '#f59e0b' },
]

/* ── Animated counter ──────────────────────────── */
function AnimatedCount({ target, suffix, duration = 2000, inView }) {
  const [count, setCount] = useState(0)

  useEffect(() => {
    if (!inView) return
    const start     = Date.now()
    const startVal  = target > 100 ? target - 80 : 0
    const interval  = setInterval(() => {
      const elapsed = Date.now() - start
      const progress = Math.min(elapsed / duration, 1)
      const eased  = 1 - Math.pow(1 - progress, 3)
      setCount(Math.floor(startVal + (target - startVal) * eased))
      if (progress === 1) clearInterval(interval)
    }, 16)
    return () => clearInterval(interval)
  }, [inView, target, duration])

  return <>{count}{suffix}</>
}

/* ── Mission pillars ───────────────────────────── */
const pillars = [
  {
    icon: Cpu,
    title: 'AI-Native',
    desc: 'Every product is built from the ground up with AI at its core, not bolted on afterward.',
    color: '#00d4ff',
  },
  {
    icon: Users,
    title: 'Enterprise-Grade',
    desc: 'SOC 2 compliant, multi-tenant, with SSO, RBAC, and enterprise support SLAs.',
    color: '#8b5cf6',
  },
  {
    icon: Globe2,
    title: 'Global Scale',
    desc: 'Multi-region cloud deployments serving financial services, healthcare, and retail worldwide.',
    color: '#06ffd4',
  },
]

export default function AboutSection() {
  const ref    = useRef(null)
  const inView = useInView(ref, { once: true, margin: '-80px' })

  return (
    <section id="about" className="py-24 px-6">
      <div className="max-w-7xl mx-auto">
        {/* Heading */}
        <motion.div
          ref={ref}
          className="text-center mb-16"
          initial={{ opacity: 0, y: 40 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.7 }}
        >
          <p className="text-xs font-bold tracking-widest uppercase text-[#8b5cf6] mb-4">
            Who We Are
          </p>
          <h2 className="text-4xl md:text-5xl font-bold text-white mb-5">
            Built for <span className="gradient-text">Enterprise Scale</span>
          </h2>
          <p className="text-white/50 text-lg max-w-3xl mx-auto leading-relaxed">
            Founded in 2018, Acme Enterprise Solutions is a global provider of cloud-native analytics,
            cybersecurity management, and AI-driven automation software.
          </p>
        </motion.div>

        {/* Stats row */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-5 mb-20">
          {stats.map(({ value, suffix, label, icon: Icon, color }, i) => (
            <motion.div
              key={label}
              initial={{ opacity: 0, scale: 0.85 }}
              animate={inView ? { opacity: 1, scale: 1 } : {}}
              transition={{ duration: 0.5, delay: i * 0.1 }}
              className="glass rounded-2xl p-6 text-center group hover:scale-105 transition-transform duration-300"
              style={{ boxShadow: `0 8px 32px ${color}15` }}
            >
              <div
                className="w-10 h-10 rounded-xl mx-auto mb-4 flex items-center justify-center"
                style={{ background: `${color}18`, border: `1px solid ${color}30` }}
              >
                <Icon className="w-5 h-5" style={{ color }} />
              </div>
              <div
                className="stat-number font-bold mb-1"
                style={{ color }}
              >
                <AnimatedCount target={value} suffix={suffix} inView={inView} />
              </div>
              <p className="text-white/50 text-xs font-medium tracking-wide uppercase">{label}</p>
            </motion.div>
          ))}
        </div>

        {/* Mission pillars */}
        <div className="grid md:grid-cols-3 gap-6">
          {pillars.map(({ icon: Icon, title, desc, color }, i) => (
            <motion.div
              key={title}
              initial={{ opacity: 0, y: 40 }}
              animate={inView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.6, delay: 0.4 + i * 0.12 }}
              className="glass rounded-2xl p-7 group hover:border-white/15 transition-colors duration-300"
              style={{ border: `1px solid ${color}20` }}
            >
              <div
                className="w-12 h-12 rounded-2xl flex items-center justify-center mb-5"
                style={{ background: `${color}15`, border: `1px solid ${color}25` }}
              >
                <Icon className="w-6 h-6" style={{ color }} />
              </div>
              <h3 className="text-lg font-bold text-white mb-3">{title}</h3>
              <p className="text-white/50 text-sm leading-relaxed">{desc}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}
