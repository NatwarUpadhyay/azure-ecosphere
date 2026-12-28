import { useEffect, useRef, useState } from "react";

const CHIPS = [
  "I prefer EUR currency and short answers.",
  "Which currency should I use?",
  "From now on I prefer USD currency.",
  "Forget my currency preference",
  "To review a pull request, check test coverage first, then new dependencies.",
  "password=hunter2",
];

function CloseIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M4 4l8 8M12 4l-8 8" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

function itemBadge(item) {
  return (
    <span className="pill pill-type">
      {item.type}
      {item.key ? "/" + item.key : ""}
    </span>
  );
}

function TurnCard({ message, turn }) {
  return (
    <article className="turn">
      <div className="bubble user">{message}</div>
      <div className="bubble answer">{turn.answer}</div>
      <div className="turn-meta">
        <span className="pill">session {turn.session_id}</span>
        {turn.remembered.length > 0 && <span className="pill pill-ok">+{turn.remembered.length} stored</span>}
        {turn.recalled.length > 0 && <span className="pill pill-score">{turn.recalled.length} recalled</span>}
        {turn.citations && turn.citations.length > 0 && (
          <span className="pill pill-type">{turn.citations.length} citation(s)</span>
        )}
        {turn.forgotten > 0 && <span className="pill pill-warn">{turn.forgotten} forgotten</span>}
        {turn.rejected.length > 0 && <span className="pill pill-danger">refused (secret)</span>}
        {turn.limited && turn.limited.length > 0 && <span className="pill pill-warn">item limit reached</span>}
        {turn.answer_source === "model" && (
          <span className="pill pill-ok">{turn.answer_model || "model"}</span>
        )}
        {turn.answer_source === "model_fallback" && (
          <span className="pill pill-warn">model failed · fallback</span>
        )}
      </div>
      <div className="trace">
        {turn.steps.map((s, i) => (
          <div key={i} className={"trace-step status-" + s.status}>
            <span className="trace-dot" />
            <strong>{s.title}</strong>
            <span>{s.detail}</span>
          </div>
        ))}
      </div>
      {turn.remembered.length > 0 && (
        <div className="turn-items">
          <span className="turn-items-title">Saved</span>
          {turn.remembered.map((item, i) => (
            <div key={i} className="mini-item">
              {itemBadge(item)}
              <span>{item.content}</span>
            </div>
          ))}
        </div>
      )}
      {turn.recalled.length > 0 && (
        <div className="turn-items">
          <span className="turn-items-title">Recalled</span>
          {turn.recalled.map((hit, i) => (
            <div key={i} className="mini-item">
              {itemBadge(hit.item)}
              <span className="score">{Number(hit.score).toFixed(2)}</span>
              <span>{hit.item.content}</span>
            </div>
          ))}
        </div>
      )}
      {turn.citations && turn.citations.length > 0 && (
        <div className="turn-items">
          <span className="turn-items-title">Knowledge</span>
          {turn.citations.map((citation, i) => (
            <div key={i} className="mini-item">
              <span className="pill pill-type">{citation.title}</span>
              <span>{citation.content}</span>
            </div>
          ))}
        </div>
      )}
    </article>
  );
}

export default function ChatPanel({ transcript, onSend, onNewSession, onChip }) {
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const transcriptRef = useRef(null);

  useEffect(() => {
    const box = transcriptRef.current;
    if (box && transcript.length > 0) box.scrollTop = box.scrollHeight;
  }, [transcript]);

  async function submit(event) {
    event.preventDefault();
    const message = input.trim();
    if (!message || sending) return;
    setInput("");
    setSending(true);
    try {
      await onSend(message);
    } finally {
      setSending(false);
    }
  }

  async function clickChip(message) {
    if (sending) return;
    setSending(true);
    try {
      await onChip(message);
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="panel active" id="panel-chat" role="tabpanel" aria-labelledby="tab-chat">
      <div className="card" data-reveal>
        <div className="card-head">
          <div>
            <h2>Chat with the harness</h2>
            <p className="hint">
              Each message runs the steps above. Knowledge is optional: when no knowledge index is configured, that step
              is skipped. Extraction is rule-based and the reply is deterministic — no model needed. Use a chip, or run
              the full demo to watch remember, recall, supersede, forget, and secret refusal.
            </p>
          </div>
          <button id="new-session" className="btn ghost" onClick={onNewSession}>
            <CloseIcon />
            <span className="btn-label">New session</span>
          </button>
        </div>
        <div id="transcript" className="transcript" ref={transcriptRef} role="log" aria-live="polite" aria-busy={sending} aria-label="Conversation">
          {transcript.length === 0 ? (
            <p className="empty">No messages yet. Start a new session by saying what you prefer.</p>
          ) : (
            transcript.map((entry) =>
              entry.kind === "break" ? (
                <div key={entry.id} className="session-break">
                  new session · no chat history, only stored memory
                </div>
              ) : (
                <TurnCard key={entry.id} message={entry.message} turn={entry.turn} />
              )
            )
          )}
        </div>
        <div className="chips-row">
          <span className="chips-label">Try</span>
          <div className="chips" id="chips">
            {CHIPS.map((message) => (
              <button key={message} className="chip" onClick={() => clickChip(message)} disabled={sending}>
                {message}
              </button>
            ))}
          </div>
        </div>
        <form id="turn-form" className="turn-form" onSubmit={submit}>
          <input
            id="turn-input"
            aria-label="Message"
            placeholder="Type a message… e.g. I prefer EUR currency."
            autoComplete="off"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="btn primary" disabled={sending}>
            {sending ? "Sending…" : "Send"}
          </button>
        </form>
      </div>
    </section>
  );
}
