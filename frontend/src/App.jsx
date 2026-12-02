import { useState, useRef, useEffect } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const EXAMPLES = [
  "Who is eligible for PM-KISAN?",
  "What documents do I need for Ayushman Bharat?",
  "How much subsidy does PMAY give?",
];

function Sources({ sources, answer }) {
  const [open, setOpen] = useState(null);
  const cited = new Set([...answer.matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1])));
  return (
    <div className="sources">
      {sources.map((s, i) => !cited.has(i + 1) ? null : (
        <div key={i} className="source">
          <button onClick={() => setOpen(open === i ? null : i)}>
            <b>[{i + 1}]</b> {s.source}, p.{s.page}
          </button>
          {open === i && <p>{s.text}</p>}
        </div>
      ))}
    </div>
  );
}


export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
  endRef.current?.scrollIntoView({ behavior: "smooth" });} , [messages, loading]);

  async function send(text) {
    const question = (text ?? input).trim();
    if (!question || loading) return;
    const history = messages.map(({ role, content }) => ({ role, content }));
    setMessages((m) => [...m, { role: "user", content: question }]);
    setInput("");
    setLoading(true);
    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, history }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Request failed");
      setMessages((m) => [...m, { role: "assistant", content: data.answer, sources: data.sources }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: `Could not get an answer: ${e.message}`, error: true }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header>
        <h1>Scheme Sahayak</h1>
        <p>Ask about Indian government schemes. Answers come from official documents, with the source shown.</p>
      </header>

      <main>
        {messages.length === 0 && (
          <div className="examples">
            <p>Try asking:</p>
            {EXAMPLES.map((q) => (
              <button key={q} onClick={() => send(q)}>{q}</button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role} ${m.error ? "error" : ""}`}>
            <div className="bubble">{m.content }</div>
            {m.sources && <Sources sources={m.sources} answer={m.content} />}
          </div>
        ))}
        {loading && <div className="msg assistant"><div className="bubble dim">Searching documents…</div></div>}
        <div ref={endRef} />
      </main>

      <footer>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Ask something related to government schemes"
          aria-label="Your question"
        />
        <button onClick={() => send()} disabled={loading || !input.trim()}>Ask</button>
      </footer>
    </div>
  );
}
