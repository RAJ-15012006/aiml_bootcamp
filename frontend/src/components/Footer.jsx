import { Zap, Twitter, Linkedin, Github, Mail, MapPin, Phone } from 'lucide-react'

const footerLinks = {
  Products: ['DataPulse', 'ShieldX', 'AI Studio', 'Pricing'],
  Company:  ['About Us', 'Careers', 'Blog', 'Press'],
  Legal:    ['Privacy Policy', 'Terms of Service', 'Security', 'Compliance'],
  Support:  ['Documentation', 'API Reference', 'Status Page', 'Contact Us'],
}

export default function Footer() {
  return (
    <footer id="contact" className="pt-16 pb-8 px-6">
      <div className="max-w-7xl mx-auto">
        {/* Top: brand + links */}
        <div className="grid md:grid-cols-5 gap-10 mb-12">
          {/* Brand column */}
          <div className="md:col-span-1">
            <div className="flex items-center gap-2 mb-5">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#00d4ff] to-[#8b5cf6] flex items-center justify-center">
                <Zap className="w-4 h-4 text-white" strokeWidth={2.5} />
              </div>
              <span className="font-bold text-lg tracking-tight text-white">Acme ES</span>
            </div>
            <p className="text-white/40 text-sm leading-relaxed mb-5">
              Intelligent enterprise software for the next era of business.
            </p>
            <div className="flex gap-3">
              {[Twitter, Linkedin, Github].map((Icon, i) => (
                <button key={i}
                  className="w-8 h-8 glass rounded-lg flex items-center justify-center text-white/40 hover:text-[#00d4ff] hover:border-[#00d4ff]/30 transition-colors border border-white/10">
                  <Icon className="w-3.5 h-3.5" />
                </button>
              ))}
            </div>
          </div>

          {/* Links */}
          {Object.entries(footerLinks).map(([category, links]) => (
            <div key={category}>
              <h4 className="text-white/70 font-semibold text-xs uppercase tracking-widest mb-4">
                {category}
              </h4>
              <ul className="space-y-2.5">
                {links.map(link => (
                  <li key={link}>
                    <a href="#" className="text-white/40 text-sm hover:text-white/80 transition-colors">
                      {link}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Contact strip */}
        <div className="glass rounded-2xl px-6 py-5 mb-8 grid sm:grid-cols-3 gap-4">
          {[
            { icon: MapPin, text: '101 Innovation Drive, San Francisco, CA 94105' },
            { icon: Phone,  text: '+1 (800) 555-ACME' },
            { icon: Mail,   text: 'enterprise@acme-es.com' },
          ].map(({ icon: Icon, text }) => (
            <div key={text} className="flex items-center gap-3 text-white/50 text-sm">
              <Icon className="w-4 h-4 text-[#00d4ff] flex-shrink-0" />
              {text}
            </div>
          ))}
        </div>

        {/* Bottom bar */}
        <div className="section-divider mb-6" />
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-white/30 text-xs">
          <p>© {new Date().getFullYear()} Acme Enterprise Solutions, Inc. All rights reserved.</p>
          <p>Built with ❤ using React · Three.js · FastAPI · LangChain</p>
        </div>
      </div>
    </footer>
  )
}
