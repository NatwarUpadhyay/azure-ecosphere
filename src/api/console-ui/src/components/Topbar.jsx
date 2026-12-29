import { useEffect, useState } from "react";
import Logo from "../Logo.jsx";

export const REPO_URL = "https://github.com/NatwarUpadhyay/azure-ecosphere";

const SECTIONS = [
  { id: "pitch", href: "#pitch", label: "Pitch" },
  { id: "customers", href: "#customers", label: "Customers" },
  { id: "pricing", href: "#pricing", label: "Pricing" },
  { id: "loop", href: "#loop", label: "Agent loop" },
  { id: "fork", href: "#fork", label: "For students" },
  { id: "faq", href: "#faq", label: "FAQ" },
];

export default function Topbar() {
  const [scrolled, setScrolled] = useState(false);
  const [active, setActive] = useState("");

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Highlight the nav link of the section that is in view.
  useEffect(() => {
    if (!("IntersectionObserver" in window)) return undefined;
    const visible = new Map();
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => visible.set(entry.target.id, entry.isIntersecting));
        const current = SECTIONS.find((section) => visible.get(section.id));
        setActive(current ? current.id : "");
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    SECTIONS.forEach((section) => {
      const el = document.getElementById(section.id);
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, []);

  return (
    <header className={"topbar" + (scrolled ? " is-scrolled" : "")}>
      <div className="shell topbar-inner">
        <a className="brand" href="#top" aria-label="Ecosphere home">
          <Logo />
          <span className="brand-text">
            <span className="brand-title">Ecosphere</span>
            <span className="brand-sub">Governed memory for Azure AI agents</span>
          </span>
        </a>
        <nav className="topnav" aria-label="Page sections">
          {SECTIONS.map((section) => (
            <a key={section.id} href={section.href} className={active === section.id ? "active" : ""} aria-current={active === section.id ? "true" : undefined}>
              {section.label}
            </a>
          ))}
          <a className="btn primary small nav-cta" href="#demo">
            Live demo
          </a>
          <a className="nav-github" href={REPO_URL} target="_blank" rel="noreferrer">
            <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
              <path
                d="M8 .5a7.5 7.5 0 0 0-2.37 14.62c.37.07.51-.16.51-.36v-1.3c-2.08.45-2.52-.9-2.52-.9-.34-.87-.83-1.1-.83-1.1-.68-.47.05-.46.05-.46.75.05 1.15.77 1.15.77.67 1.15 1.76.82 2.19.63.07-.49.26-.82.48-1.01-1.66-.19-3.41-.83-3.41-3.7 0-.82.29-1.49.77-2.01-.08-.19-.33-.95.07-1.99 0 0 .63-.2 2.06.77a7.1 7.1 0 0 1 3.75 0c1.43-.97 2.06-.77 2.06-.77.4 1.04.15 1.8.07 1.99.48.52.77 1.19.77 2.01 0 2.88-1.75 3.51-3.42 3.7.27.23.51.68.51 1.38v2.05c0 .2.14.43.52.36A7.5 7.5 0 0 0 8 .5Z"
                fill="currentColor"
              />
            </svg>
            GitHub
          </a>
        </nav>
      </div>
      <nav className="mobile-nav shell" aria-label="Page sections">
        {SECTIONS.map((section) => (
          <a key={section.id} href={section.href} className={active === section.id ? "active" : ""} aria-current={active === section.id ? "true" : undefined}>
            {section.label}
          </a>
        ))}
      </nav>
      <div className="scroll-progress" aria-hidden="true" />
    </header>
  );
}
