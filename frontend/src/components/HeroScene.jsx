import { useRef, useMemo } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Sphere, MeshDistortMaterial, Float, Stars } from '@react-three/drei'
import { motion } from 'framer-motion'
import * as THREE from 'three'

/* ── Floating geometric shape ──────────────────── */
function FloatingShape({ position, color, speed = 1, scale = 1, shape = 'icosa' }) {
  const meshRef = useRef()

  useFrame((state) => {
    if (!meshRef.current) return
    meshRef.current.rotation.x = state.clock.elapsedTime * 0.3 * speed
    meshRef.current.rotation.y = state.clock.elapsedTime * 0.4 * speed
  })

  const geometry = useMemo(() => {
    if (shape === 'torus')    return <torusKnotGeometry args={[0.5, 0.18, 128, 16]} />
    if (shape === 'octa')     return <octahedronGeometry args={[0.7]} />
    if (shape === 'dodeca')   return <dodecahedronGeometry args={[0.6]} />
    return <icosahedronGeometry args={[0.7, 1]} />
  }, [shape])

  return (
    <Float speed={speed * 1.5} rotationIntensity={0.4} floatIntensity={0.8}>
      <mesh ref={meshRef} position={position} scale={scale}>
        {geometry}
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.5}
          metalness={0.8}
          roughness={0.1}
          wireframe={false}
          transparent
          opacity={0.85}
        />
      </mesh>
    </Float>
  )
}

/* ── Particle field ────────────────────────────── */
function ParticleField({ count = 4000 }) {
  const pointsRef = useRef()

  const [positions, colors] = useMemo(() => {
    const pos = new Float32Array(count * 3)
    const col = new Float32Array(count * 3)
    const palette = [
      new THREE.Color('#00d4ff'),
      new THREE.Color('#8b5cf6'),
      new THREE.Color('#06ffd4'),
      new THREE.Color('#3b82f6'),
    ]
    for (let i = 0; i < count; i++) {
      pos[i * 3]     = (Math.random() - 0.5) * 40
      pos[i * 3 + 1] = (Math.random() - 0.5) * 40
      pos[i * 3 + 2] = (Math.random() - 0.5) * 30
      const c = palette[Math.floor(Math.random() * palette.length)]
      col[i * 3]     = c.r
      col[i * 3 + 1] = c.g
      col[i * 3 + 2] = c.b
    }
    return [pos, col]
  }, [count])

  useFrame((state) => {
    if (!pointsRef.current) return
    pointsRef.current.rotation.y = state.clock.elapsedTime * 0.015
    pointsRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.008) * 0.05
  })

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        <bufferAttribute attach="attributes-color"    args={[colors,    3]} />
      </bufferGeometry>
      <pointsMaterial size={0.06} vertexColors sizeAttenuation transparent opacity={0.8} />
    </points>
  )
}

/* ── Mouse-parallax camera ─────────────────────── */
function CameraRig() {
  const mouse = useRef([0, 0])

  useFrame(({ camera, gl }) => {
    const canvas = gl.domElement
    canvas.onmousemove = (e) => {
      mouse.current = [
        (e.clientX / window.innerWidth  - 0.5) * 2,
        (e.clientY / window.innerHeight - 0.5) * 2,
      ]
    }
    camera.position.x += (mouse.current[0] * 1.2 - camera.position.x) * 0.02
    camera.position.y += (-mouse.current[1] * 0.8 - camera.position.y) * 0.02
    camera.lookAt(0, 0, 0)
  })
  return null
}

/* ── 3D Scene ──────────────────────────────────── */
function Scene() {
  return (
    <>
      <ambientLight intensity={0.3} />
      <pointLight position={[10, 10, 10]}  color="#00d4ff" intensity={2} />
      <pointLight position={[-10, -5, -5]} color="#8b5cf6" intensity={1.5} />
      <pointLight position={[0,  15, -10]} color="#06ffd4" intensity={1} />

      <Stars radius={80} depth={50} count={3000} factor={3} saturation={0} fade speed={1} />
      <ParticleField count={4000} />

      {/* Floating shapes */}
      <FloatingShape position={[-5,  2, -3]} color="#00d4ff" speed={0.8} scale={1.4} shape="icosa"  />
      <FloatingShape position={[ 5,  1, -5]} color="#8b5cf6" speed={1.0} scale={1.1} shape="torus"  />
      <FloatingShape position={[-3, -3, -6]} color="#06ffd4" speed={0.6} scale={0.9} shape="octa"   />
      <FloatingShape position={[ 4, -2, -4]} color="#3b82f6" speed={1.2} scale={1.0} shape="dodeca" />
      <FloatingShape position={[ 0,  4, -8]} color="#a855f7" speed={0.7} scale={1.3} shape="icosa"  />
      <FloatingShape position={[-6, -1, -7]} color="#06b6d4" speed={0.9} scale={0.8} shape="torus"  />

      {/* Central glowing orb */}
      <Float speed={2} rotationIntensity={0.2} floatIntensity={1}>
        <Sphere args={[1.2, 64, 64]} position={[0, 0, -3]}>
          <MeshDistortMaterial
            color="#0a0a2a"
            emissive="#00d4ff"
            emissiveIntensity={0.3}
            distort={0.4}
            speed={2}
            metalness={0.9}
            roughness={0.1}
            transparent
            opacity={0.6}
          />
        </Sphere>
      </Float>

      <CameraRig />
    </>
  )
}

/* ── Hero Section ──────────────────────────────── */
export default function HeroScene() {
  return (
    <div className="relative w-full h-screen hero-bg overflow-hidden">
      {/* 3D Canvas */}
      <div className="absolute inset-0">
        <Canvas
          camera={{ position: [0, 0, 8], fov: 60 }}
          gl={{ antialias: true, alpha: true }}
          dpr={[1, 2]}
        >
          <Scene />
        </Canvas>
      </div>

      {/* Hero Text Overlay */}
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6 z-10">
        {/* Badge */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.6 }}
          className="mb-6"
        >
          <span className="glass px-4 py-2 rounded-full text-xs font-semibold tracking-widest uppercase text-[#00d4ff] border border-[#00d4ff]/30">
            ✦ Enterprise AI Solutions ✦
          </span>
        </motion.div>

        {/* Main heading */}
        <motion.h1
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4, duration: 0.8, ease: 'easeOut' }}
          className="text-5xl md:text-7xl lg:text-8xl font-bold tracking-tight mb-6 leading-none"
        >
          <span className="text-white">Acme</span>{' '}
          <span className="gradient-text">Enterprise</span>
          <br />
          <span className="text-white/90">Solutions</span>
        </motion.h1>

        {/* Tagline */}
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6, duration: 0.7 }}
          className="text-lg md:text-xl text-white/60 max-w-2xl mb-10 font-inter leading-relaxed"
        >
          Accelerating intelligent decision-making through secure, scalable
          cloud-native analytics, cybersecurity, and AI automation platforms.
        </motion.p>

        {/* CTA Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8, duration: 0.6 }}
          className="flex flex-col sm:flex-row gap-4"
        >
          <a
            href="#products"
            className="btn-glow bg-[#00d4ff] text-[#050510] font-semibold px-8 py-4 rounded-xl text-sm tracking-wide hover:bg-white transition-all duration-300"
          >
            Explore Products →
          </a>
          <a
            href="#about"
            className="glass border border-white/20 text-white font-medium px-8 py-4 rounded-xl text-sm tracking-wide hover:border-[#00d4ff]/50 hover:text-[#00d4ff] transition-all duration-300"
          >
            Learn More
          </a>
        </motion.div>

        {/* Scroll indicator */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1.4, duration: 0.6 }}
          className="absolute bottom-10 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2"
        >
          <span className="text-white/30 text-xs tracking-widest uppercase">Scroll</span>
          <div className="w-px h-12 bg-gradient-to-b from-[#00d4ff]/60 to-transparent animate-pulse" />
        </motion.div>
      </div>

      {/* Bottom gradient fade */}
      <div className="absolute bottom-0 left-0 right-0 h-40 bg-gradient-to-t from-[#050510] to-transparent z-10 pointer-events-none" />
    </div>
  )
}
