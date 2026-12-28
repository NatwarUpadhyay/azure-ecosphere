// The Ecosphere globe mark. Same shape as docs/assets/hero-animated.svg.
export default function Logo({ className = "logo" }) {
  return (
    <svg className={className} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <defs>
        <radialGradient id="logoGlobe" cx="38%" cy="30%" r="78%">
          <stop offset="0" stopColor="#d6f3ff" />
          <stop offset="0.45" stopColor="#4c9aff" />
          <stop offset="1" stopColor="#14508f" />
        </radialGradient>
      </defs>
      <rect x="0.5" y="0.5" width="39" height="39" rx="11" fill="#0f1621" stroke="#2b3a50" />
      <circle cx="20" cy="20" r="11.5" fill="url(#logoGlobe)" />
      <ellipse cx="20" cy="20" rx="11.5" ry="4.6" fill="none" stroke="#06121f" strokeOpacity="0.55" strokeWidth="1.1" />
      <ellipse cx="20" cy="20" rx="5.4" ry="11.5" fill="none" stroke="#06121f" strokeOpacity="0.42" strokeWidth="1.1" />
      <ellipse cx="20" cy="20" rx="17" ry="5.8" fill="none" stroke="#8cc4ff" strokeOpacity="0.8" strokeWidth="1.1" transform="rotate(-24 20 20)" />
      <circle cx="34" cy="13" r="1.7" fill="#f2fbff" />
    </svg>
  );
}
