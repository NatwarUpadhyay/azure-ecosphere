import { useEffect, useRef, useState } from "react";

const TABS = [
  {
    id: "local",
    label: "Local",
    hint: "Python 3.11+ only. No Azure account, no model, no cost. On Windows, activate with .venv\\Scripts\\activate.",
    code: [
      "git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git",
      "cd azure-ecosphere/src/api",
      "python -m venv .venv && source .venv/bin/activate",
      "pip install -r requirements-dev.txt",
      "uvicorn app.main:app --reload --port 8000",
    ],
  },
  {
    id: "docker",
    label: "Docker",
    hint: "The same image that runs on Azure Container Apps. Non-root user, health check built in.",
    code: ["docker build -t ecosphere-api src/api", "docker run -p 8000:8000 ecosphere-api"],
  },
  {
    id: "azure",
    label: "Azure",
    hint: "Bicep template, 0 compile errors. A live deploy is not verified yet: run the cloud gates in docs/release-checklist.md in your subscription.",
    code: ["azd auth login", "azd env new ecosphere-dev", "azd up"],
  },
];

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Fallback for browsers without the async clipboard (needs a user gesture).
    try {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      area.remove();
      return ok;
    } catch {
      return false;
    }
  }
}

function CopyIcon({ done }) {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      {done ? (
        <path d="M3.5 8.5 6.5 11.5 12.5 4.5" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path
          d="M6 5.5V4a1 1 0 0 1 1-1h4.5a1 1 0 0 1 1 1V9a1 1 0 0 1-1 1H10M4.5 6h4.5a1 1 0 0 1 1 1v5a1 1 0 0 1-1 1H4.5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}
    </svg>
  );
}

export default function Quickstart() {
  const [tab, setTab] = useState("local");
  const [copied, setCopied] = useState("");
  const timer = useRef(null);
  const tabRefs = useRef({});
  const active = TABS.find((t) => t.id === tab) || TABS[0];

  useEffect(() => () => clearTimeout(timer.current), []);

  function onTabKeyDown(event) {
    const index = TABS.findIndex((t) => t.id === tab);
    let next = null;
    if (event.key === "ArrowRight") next = (index + 1) % TABS.length;
    else if (event.key === "ArrowLeft") next = (index - 1 + TABS.length) % TABS.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = TABS.length - 1;
    if (next === null) return;
    event.preventDefault();
    setTab(TABS[next].id);
    setCopied("");
    tabRefs.current[TABS[next].id]?.focus();
  }

  async function onCopy() {
    const ok = await copyText(active.code.join("\n"));
    setCopied(ok ? tab : "error");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setCopied(""), 1800);
  }

  const status = copied === "error" ? "Copy failed — select the text" : copied === tab ? "Copied" : "Copy";

  return (
    <section className="section quickstart" id="quickstart">
      <div className="shell">
        <div className="quickstart-grid">
          <div className="section-head quickstart-head" data-reveal>
            <span className="eyebrow">Quickstart</span>
            <h2>Two minutes from clone to “it remembers”.</h2>
            <p>
              One command starts the API and the console together. Every button in the demo below then calls that
              server. In Azure, the same app runs on Container Apps with Cosmos DB.
            </p>
            <ul className="quickstart-points">
              <li>Copy the command that fits your machine.</li>
              <li>No key, no account, no network call in local mode.</li>
              <li>
                The Azure path is one <code>azd up</code> after you check the release gates.
              </li>
            </ul>
          </div>

          <div className="qs-card" data-reveal>
            <div className="qs-tabs" role="tablist" aria-label="Quickstart options">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  ref={(el) => {
                    tabRefs.current[t.id] = el;
                  }}
                  type="button"
                  role="tab"
                  id={"qs-tab-" + t.id}
                  aria-selected={tab === t.id}
                  aria-controls="qs-panel"
                  tabIndex={tab === t.id ? 0 : -1}
                  className={"qs-tab" + (tab === t.id ? " active" : "")}
                  onClick={() => {
                    setTab(t.id);
                    setCopied("");
                  }}
                  onKeyDown={onTabKeyDown}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <div id="qs-panel" className="qs-panel" role="tabpanel" aria-labelledby={"qs-tab-" + active.id}>
              <div className="qs-code-head">
                <span className="qs-hint">{active.hint}</span>
                <button
                  type="button"
                  id="qs-copy"
                  className={"btn ghost small qs-copy" + (copied === tab ? " is-copied" : "")}
                  onClick={onCopy}
                  aria-label={`Copy the ${active.label} commands`}
                >
                  <CopyIcon done={copied === tab} />
                  <span className="btn-label" aria-live="polite">
                    {status}
                  </span>
                </button>
              </div>
              <pre className="qs-code" tabIndex={0} aria-label={`${active.label} commands`}>
                <code>
                  {active.code.map((line) => (
                    <span key={line} className="qs-line">
                      {line}
                    </span>
                  ))}
                </code>
              </pre>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
