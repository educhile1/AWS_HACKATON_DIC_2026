import { useId } from 'react'

const SIZE_MAP = {
  sm: 'h-9 w-9',
  md: 'h-10 w-10',
  lg: 'h-12 w-12',
}

export function BrandMark({ size = 'md', className = '' }) {
  const uid = useId().replace(/:/g, '')
  const bgId = `bv-bg-${uid}`
  const pinId = `bv-pin-${uid}`
  const sparkId = `bv-spark-${uid}`

  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      className={`${SIZE_MAP[size] || SIZE_MAP.md} shrink-0 drop-shadow-md ${className}`}
    >
      <defs>
        <linearGradient id={bgId} x1="4" y1="4" x2="60" y2="60" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#0f172a" />
          <stop offset="55%" stopColor="#064e3b" />
          <stop offset="100%" stopColor="#0f766e" />
        </linearGradient>
        <linearGradient id={pinId} x1="16" y1="10" x2="48" y2="56" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#6ee7b7" />
          <stop offset="50%" stopColor="#10b981" />
          <stop offset="100%" stopColor="#06b6d4" />
        </linearGradient>
        <linearGradient id={sparkId} x1="44" y1="9" x2="54" y2="21" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#fef08a" />
          <stop offset="100%" stopColor="#f59e0b" />
        </linearGradient>
      </defs>

      <rect x="2" y="2" width="60" height="60" rx="16" fill={`url(#${bgId})`} />
      <rect
        x="2.75"
        y="2.75"
        width="58.5"
        height="58.5"
        rx="15.25"
        stroke="white"
        strokeOpacity="0.18"
        strokeWidth="1.5"
      />
      <ellipse cx="32" cy="54.5" rx="11" ry="2.6" fill="#34d399" fillOpacity="0.28" />
      <path
        d="M32 10C21.8 10 13.8 17.9 13.8 27.8C13.8 39.4 27.6 50.6 31.1 53.3C31.6 53.7 32.4 53.7 32.9 53.3C36.4 50.6 50.2 39.4 50.2 27.8C50.2 17.9 42.2 10 32 10Z"
        fill={`url(#${pinId})`}
      />
      <path
        d="M21 26.8L32 18.2L43 26.8"
        stroke="#0f172a"
        strokeOpacity="0.22"
        strokeWidth="3.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M21 26.2L32 17.6L43 26.2"
        stroke="#ffffff"
        strokeWidth="3.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M32 39.4C32 39.4 23.6 34.4 23.6 29.5C23.6 27.1 25.4 25.4 27.7 25.4C29.4 25.4 31 26.4 32 27.9C33 26.4 34.6 25.4 36.3 25.4C38.6 25.4 40.4 27.1 40.4 29.5C40.4 34.4 32 39.4 32 39.4Z"
        fill="#ffffff"
      />
      <path
        d="M49.5 9.5L51 13.3L54.8 14.8L51 16.3L49.5 20.1L48 16.3L44.2 14.8L48 13.3L49.5 9.5Z"
        fill={`url(#${sparkId})`}
      />
    </svg>
  )
}

export default function BrandLogo({
  size = 'md',
  dark = false,
  compact = false,
  className = '',
}) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <BrandMark size={size} />
      {!compact && (
        <span className="inline-flex items-baseline gap-1 font-extrabold tracking-tight">
          <span className={dark ? 'text-white' : 'text-slate-900'}>Barrio</span>
          <span
            className={`bg-gradient-to-r bg-clip-text text-transparent ${
              dark ? 'from-emerald-300 to-cyan-300' : 'from-emerald-600 to-teal-600'
            }`}
          >
            Vivo
          </span>
          <span
            className={`ml-0.5 rounded-md px-1.5 py-0.5 text-[10px] font-black uppercase tracking-wider ${
              dark
                ? 'bg-emerald-400/20 text-emerald-300 ring-1 ring-emerald-400/30'
                : 'bg-slate-900 text-emerald-300'
            }`}
          >
            AI
          </span>
        </span>
      )}
    </span>
  )
}
