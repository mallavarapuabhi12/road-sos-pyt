// Sleek top-down metallic golden sedan vector matching the live tracking radar aesthetic.
export function TopDownCarIllustration({ className = 'w-28 h-52' }) {
  return (
    <svg viewBox="0 0 140 280" className={className} role="img" aria-label="Vehicle tracking illustration">
      <defs>
        <linearGradient id="carBody" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#D49A14" />
          <stop offset="22%" stopColor="#F5CC4F" />
          <stop offset="50%" stopColor="#FFE484" />
          <stop offset="78%" stopColor="#F2BE3E" />
          <stop offset="100%" stopColor="#C4890E" />
        </linearGradient>
        <linearGradient id="glassGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1E2026" />
          <stop offset="50%" stopColor="#343844" />
          <stop offset="100%" stopColor="#111216" />
        </linearGradient>
        <filter id="carShadow" x="-30%" y="-10%" width="160%" height="125%">
          <feDropShadow dx="0" dy="10" stdDeviation="8" floodColor="#111114" floodOpacity="0.22" />
        </filter>
      </defs>

      <g filter="url(#carShadow)">
        {/* Wheels */}
        <rect x="14" y="48" width="12" height="36" rx="5" fill="#18191D" />
        <rect x="114" y="48" width="12" height="36" rx="5" fill="#18191D" />
        <rect x="14" y="190" width="12" height="38" rx="5" fill="#18191D" />
        <rect x="114" y="190" width="12" height="38" rx="5" fill="#18191D" />

        {/* Side mirrors */}
        <ellipse cx="16" cy="96" rx="10" ry="5" fill="#E6AF2E" stroke="#B67F0B" strokeWidth="1" />
        <ellipse cx="124" cy="96" rx="10" ry="5" fill="#E6AF2E" stroke="#B67F0B" strokeWidth="1" />

        {/* Main chassis */}
        <path
          d="M36 16 C52 8, 88 8, 104 16 C116 22, 120 44, 120 74 L120 218 C120 248, 112 266, 98 270 C82 274, 58 274, 42 270 C28 266, 20 248, 20 218 L20 74 C20 44, 24 22, 36 16 Z"
          fill="url(#carBody)"
          stroke="#C2880E"
          strokeWidth="1.2"
        />

        {/* Hood creases */}
        <path d="M40 34 Q44 68 38 84" stroke="#C88E11" strokeWidth="1.4" fill="none" opacity="0.55" />
        <path d="M100 34 Q96 68 102 84" stroke="#C88E11" strokeWidth="1.4" fill="none" opacity="0.55" />

        {/* Front windshield */}
        <path d="M33 88 Q70 76 107 88 L101 124 Q70 116 39 124 Z" fill="url(#glassGrad)" />

        {/* Roof & sunroof */}
        <rect x="37" y="122" width="66" height="72" rx="14" fill="url(#carBody)" opacity="0.96" />
        <rect x="44" y="129" width="52" height="36" rx="8" fill="#17191E" opacity="0.88" />

        {/* Rear windshield */}
        <path d="M38 196 Q70 202 102 196 L106 226 Q70 236 34 226 Z" fill="url(#glassGrad)" />

        {/* Headlights */}
        <path d="M29 25 Q39 18 50 22" stroke="#FFFBEB" strokeWidth="4" strokeLinecap="round" fill="none" opacity="0.95" />
        <path d="M90 22 Q101 18 111 25" stroke="#FFFBEB" strokeWidth="4" strokeLinecap="round" fill="none" opacity="0.95" />

        {/* Taillights */}
        <path d="M29 262 Q40 267 52 265" stroke="#DC2626" strokeWidth="4" strokeLinecap="round" fill="none" />
        <path d="M88 265 Q100 267 111 262" stroke="#DC2626" strokeWidth="4" strokeLinecap="round" fill="none" />
      </g>
    </svg>
  );
}
