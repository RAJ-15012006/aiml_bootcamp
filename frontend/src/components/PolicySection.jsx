import { useRef, useState } from 'react'
import { motion, useInView, AnimatePresence } from 'framer-motion'
import { Home, DollarSign, Clock, Shield, ChevronDown } from 'lucide-react'

const tabs = [
  {
    id: 'remote',
    label: 'Remote Work',
    icon: Home,
    color: '#00d4ff',
    items: [
      {
        title: 'Home Office Stipend',
        value: '$1,200',
        desc: 'One-time setup allowance for ergonomic desk, chair, and monitor.',
      },
      {
        title: 'Internet Reimbursement',
        value: '$80 / month',
        desc: 'Monthly internet reimbursement — submit by the 5th via Concur.',
      },
      {
        title: 'Expense Receipts',
        value: 'Over $25',
        desc: 'All corporate receipts exceeding $25 must be uploaded to Concur for manager approval.',
      },
    ],
  },
  {
    id: 'hr',
    label: 'HR & Time Off',
    icon: Clock,
    color: '#8b5cf6',
    items: [
      {
        title: 'Core Working Hours',
        value: '10 AM – 4 PM',
        desc: 'Standard core hours (local time). Flexible schedule around this window.',
      },
      {
        title: 'Paid Time Off (PTO)',
        value: '20 days / year',
        desc: 'Full-time employees accrue 20 days of PTO per calendar year. Up to 5 unused days roll over.',
      },
      {
        title: 'Parental Leave',
        value: '16 weeks',
        desc: 'Primary caregivers: 16 weeks fully paid. Secondary caregivers: 8 weeks fully paid.',
      },
    ],
  },
  {
    id: 'security',
    label: 'Security',
    icon: Shield,
    color: '#06ffd4',
    items: [
      {
        title: 'Multi-Factor Authentication',
        value: 'Mandatory',
        desc: 'MFA required for all systems — hardware keys or authenticator apps only. SMS-based 2FA is prohibited.',
      },
      {
        title: 'Password Policy',
        value: '16+ chars, 90-day expiry',
        desc: 'Passwords must be at least 16 characters and expire every 90 days.',
      },
      {
        title: 'Remote Access',
        value: 'WireGuard VPN',
        desc: 'Remote access requires Enterprise WireGuard VPN with active endpoint verification.',
      },
    ],
  },
]

/* ── Expandable policy item ────────────────────── */
function PolicyItem({ item, color, index }) {
  const [open, setOpen] = useState(false)

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.08, duration: 0.4 }}
      className="glass rounded-xl overflow-hidden cursor-pointer group"
      style={{ border: `1px solid ${color}20` }}
      onClick={() => setOpen(o => !o)}
    >
      <div className="flex items-center justify-between px-5 py-4">
        <div className="flex items-center gap-4">
          <div
            className="w-2 h-2 rounded-full flex-shrink-0"
            style={{ background: color, boxShadow: `0 0 8px ${color}` }}
          />
          <div>
            <p className="text-white font-semibold text-sm">{item.title}</p>
            <p className="font-bold text-xs mt-0.5" style={{ color }}>{item.value}</p>
          </div>
        </div>
        <ChevronDown
          className="w-4 h-4 text-white/40 flex-shrink-0 transition-transform duration-300"
          style={{ transform: open ? 'rotate(180deg)' : 'rotate(0deg)' }}
        />
      </div>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="px-5 pb-4 text-white/55 text-sm leading-relaxed border-t"
            style={{ borderColor: `${color}15` }}
          >
            <p className="pt-3">{item.desc}</p>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

export default function PolicySection() {
  const [activeTab, setActiveTab] = useState('remote')
  const ref    = useRef(null)
  const inView = useInView(ref, { once: true, margin: '-80px' })
  const tab    = tabs.find(t => t.id === activeTab)

  return (
    <section id="policy" className="py-24 px-6">
      <div className="max-w-5xl mx-auto">
        {/* Heading */}
        <motion.div
          ref={ref}
          className="text-center mb-14"
          initial={{ opacity: 0, y: 40 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.7 }}
        >
          <p className="text-xs font-bold tracking-widest uppercase text-[#06ffd4] mb-4">
            Company Policies
          </p>
          <h2 className="text-4xl md:text-5xl font-bold text-white mb-5">
            Our <span className="gradient-text">Guidelines</span>
          </h2>
          <p className="text-white/50 text-lg max-w-xl mx-auto">
            Transparent policies that support our team and keep the company secure and compliant.
          </p>
        </motion.div>

        {/* Tab bar */}
        <div className="flex gap-2 mb-8 glass rounded-2xl p-1.5 w-fit mx-auto">
          {tabs.map(({ id, label, icon: Icon, color }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold transition-all duration-300 ${
                activeTab === id
                  ? 'text-white'
                  : 'text-white/40 hover:text-white/70'
              }`}
              style={
                activeTab === id
                  ? {
                      background: `${color}20`,
                      border: `1px solid ${color}40`,
                      color: color,
                    }
                  : {}
              }
            >
              <Icon className="w-4 h-4" />
              <span className="hidden sm:inline">{label}</span>
            </button>
          ))}
        </div>

        {/* Tab content */}
        <AnimatePresence mode="wait">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3 }}
            className="flex flex-col gap-3"
          >
            {tab.items.map((item, i) => (
              <PolicyItem key={item.title} item={item} color={tab.color} index={i} />
            ))}
          </motion.div>
        </AnimatePresence>
      </div>
    </section>
  )
}
