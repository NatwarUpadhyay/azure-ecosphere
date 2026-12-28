export const FLOW_STEPS = [
  { key: "receive", title: "Message", detail: "user sends a message" },
  { key: "extract", title: "Extract", detail: "find durable facts" },
  { key: "remember", title: "Remember", detail: "store, supersede, refuse secrets" },
  { key: "recall", title: "Recall", detail: "rank relevant memory" },
  { key: "knowledge", title: "Knowledge", detail: "optional: sources + citations" },
  { key: "answer", title: "Answer", detail: "reply built from memory" },
];

export function initialFlow() {
  return Object.fromEntries(FLOW_STEPS.map((s) => [s.key, { status: "", detail: s.detail }]));
}

function Arrow() {
  return (
    <div className="flow-arrow" aria-hidden="true">
      <svg viewBox="0 0 16 16" width="14" height="14">
        <path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

export default function FlowStrip({ flow }) {
  return (
    <section className="flow-wrap">
      <div className="shell">
        <div className="flow" id="flow" aria-label="Turn flow: message, extract, remember, recall, knowledge, answer">
          {FLOW_STEPS.map((step, index) => {
            const state = flow[step.key] || { status: "", detail: step.detail };
            return (
              <div key={step.key} className="flow-item">
                <div className={"flow-node " + state.status} data-step={step.key}>
                  <span className="flow-index">{index + 1}</span>
                  <div className="flow-body">
                    <strong>{step.title}</strong>
                    <span data-detail>{state.detail}</span>
                  </div>
                </div>
                {index < FLOW_STEPS.length - 1 && <Arrow />}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
