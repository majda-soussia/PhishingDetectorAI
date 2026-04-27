import { useState, useRef } from "react";

const API_URL = "http://localhost:5000";

// ── Risk color mapping ────────────────────────────────────────────────────────
const RISK = {
  HIGH:       { bg: "#ff2d2d", text: "#fff",    label: "HIGH RISK"   },
  MEDIUM:     { bg: "#ff8c00", text: "#fff",    label: "MEDIUM RISK" },
  LOW:        { bg: "#00c853", text: "#fff",    label: "LOW RISK"    },
  LEGITIMATE: { bg: "#00c853", text: "#fff",    label: "SAFE"        },
  PHISHING:   { bg: "#ff2d2d", text: "#fff",    label: "PHISHING"    },
};

// ── Animated Shield SVG ───────────────────────────────────────────────────────
function ShieldIcon({ verdict, spinning }) {
  const color = !verdict ? "#4a9eff"
    : verdict === "PHISHING" ? "#ff2d2d" : "#00c853";

  return (
    <svg width="90" height="90" viewBox="0 0 90 90" style={{
      filter: `drop-shadow(0 0 18px ${color}88)`,
      animation: spinning ? "spin 1s linear infinite" : "pulse 2s ease-in-out infinite",
      transition: "filter 0.5s ease"
    }}>
      <defs>
        <linearGradient id="shieldGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.9"/>
          <stop offset="100%" stopColor={color} stopOpacity="0.4"/>
        </linearGradient>
      </defs>
      <path
        d="M45 8 L78 22 L78 48 C78 65 62 78 45 84 C28 78 12 65 12 48 L12 22 Z"
        fill="url(#shieldGrad)"
        stroke={color}
        strokeWidth="2"
      />
      {!spinning && verdict === "PHISHING" && (
        <text x="45" y="56" textAnchor="middle" fontSize="28" fill="#fff">⚠</text>
      )}
      {!spinning && verdict === "LEGITIMATE" && (
        <text x="45" y="56" textAnchor="middle" fontSize="28" fill="#fff">✓</text>
      )}
      {!spinning && !verdict && (
        <text x="45" y="56" textAnchor="middle" fontSize="22" fill="#fff">🛡</text>
      )}
    </svg>
  );
}

// ── Probability Bar ───────────────────────────────────────────────────────────
function ProbBar({ prob }) {
  const pct     = Math.round(prob * 100);
  const color   = pct >= 85 ? "#ff2d2d" : pct >= 50 ? "#ff8c00" : "#00c853";

  return (
    <div style={{ margin: "18px 0" }}>
      <div style={{ display: "flex", justifyContent: "space-between",
                    marginBottom: 6, fontSize: 13, color: "#94a3b8" }}>
        <span>Phishing Probability</span>
        <span style={{ fontWeight: 700, color, fontSize: 15 }}>{pct}%</span>
      </div>
      <div style={{ background: "#1e293b", borderRadius: 99, height: 10, overflow: "hidden" }}>
        <div style={{
          width: `${pct}%`, height: "100%",
          background: `linear-gradient(90deg, ${color}88, ${color})`,
          borderRadius: 99,
          transition: "width 0.8s cubic-bezier(.4,0,.2,1)",
          boxShadow: `0 0 8px ${color}66`
        }} />
      </div>
    </div>
  );
}

// ── Example Emails ────────────────────────────────────────────────────────────
const EXAMPLES = [
  {
    label: "🚨 Phishing",
    subject: "URGENT: Your account will be suspended!",
    body: "Dear Customer, your account has been compromised. Click the link IMMEDIATELY to verify your identity: http://secure-login-update.xyz/verify?token=abc123free\nFailure to act within 24 hours will result in termination."
  },
  {
    label: "✅ Legitimate",
    subject: "Meeting notes from yesterday's product review",
    body: "Hi team, please find below the notes from yesterday's product review meeting.\nKey decisions: we will proceed with the Q3 roadmap as discussed.\nNext meeting is scheduled for Thursday at 3pm in room B.\nBest regards, Sarah"
  },
  {
    label: "🚨 Nigerian Fraud",
    subject: "CONFIDENTIAL BUSINESS PROPOSAL — $15.5 MILLION USD",
    body: "Dear Friend, I am DR. JAMES KOFI, senior official at the Central Bank of Nigeria. I have a business proposal of $15.5 million USD. This transaction is 100% risk free. Reply with your bank details to proceed."
  },
  {
    label: "🚨 Fake Delivery",
    subject: "Your package has been delayed — action required",
    body: "We attempted to deliver your package but failed. Please reschedule at: http://track-parcel-now.info/redeliver?id=8834\nYour package will be returned after 48 hours."
  }
];

// ── Main Component ────────────────────────────────────────────────────────────
export default function PhishingDetector() {
  const [subject,  setSubject]  = useState("");
  const [body,     setBody]     = useState("");
  const [result,   setResult]   = useState(null);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);
  const [history,  setHistory]  = useState([]);
  const resultRef = useRef(null);

  // ── Analyze ────────────────────────────────────────────────────────────────
  async function analyze() {
    if (!subject.trim() && !body.trim()) return;

    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const res = await fetch(`${API_URL}/predict`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ subject, body })
      });

      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data = await res.json();
      setResult(data);

      // Add to history
      setHistory(h => [{
        subject: subject.slice(0, 50),
        verdict: data.verdict,
        prob:    data.phishing_prob,
        time:    new Date().toLocaleTimeString()
      }, ...h].slice(0, 6));

      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 100);

    } catch (e) {
      setError(e.message.includes("fetch")
        ? "Cannot connect to backend. Make sure Flask is running on port 5000."
        : e.message);
    } finally {
      setLoading(false);
    }
  }

  function loadExample(ex) {
    setSubject(ex.subject);
    setBody(ex.body);
    setResult(null);
    setError(null);
  }

  function clear() {
    setSubject(""); setBody(""); setResult(null); setError(null);
  }

  // ── Styles ────────────────────────────────────────────────────────────────
  const s = {
    page: {
      minHeight: "100vh",
      background: "linear-gradient(135deg, #020817 0%, #0f172a 50%, #020817 100%)",
      fontFamily: "'IBM Plex Mono', 'Courier New', monospace",
      color: "#e2e8f0",
      padding: "0 0 60px 0",
    },
    header: {
      background: "rgba(15,23,42,0.95)",
      borderBottom: "1px solid #1e293b",
      padding: "20px 0",
      textAlign: "center",
      position: "sticky",
      top: 0,
      zIndex: 100,
      backdropFilter: "blur(12px)",
    },
    headerTitle: {
      fontSize: "clamp(18px,3vw,26px)",
      fontWeight: 700,
      letterSpacing: "0.15em",
      color: "#4a9eff",
      margin: 0,
    },
    headerSub: {
      fontSize: 12,
      color: "#64748b",
      letterSpacing: "0.2em",
      marginTop: 4,
    },
    main: {
      maxWidth: 860,
      margin: "0 auto",
      padding: "32px 20px",
    },
    card: {
      background: "rgba(15,23,42,0.8)",
      border: "1px solid #1e293b",
      borderRadius: 16,
      padding: "28px 32px",
      marginBottom: 24,
      backdropFilter: "blur(8px)",
    },
    label: {
      fontSize: 11,
      letterSpacing: "0.2em",
      color: "#4a9eff",
      fontWeight: 700,
      display: "block",
      marginBottom: 8,
      textTransform: "uppercase",
    },
    input: {
      width: "100%",
      background: "#0f172a",
      border: "1px solid #1e293b",
      borderRadius: 8,
      color: "#e2e8f0",
      fontFamily: "'IBM Plex Mono', monospace",
      fontSize: 14,
      padding: "12px 16px",
      outline: "none",
      transition: "border-color 0.2s",
      boxSizing: "border-box",
    },
    textarea: {
      width: "100%",
      background: "#0f172a",
      border: "1px solid #1e293b",
      borderRadius: 8,
      color: "#e2e8f0",
      fontFamily: "'IBM Plex Mono', monospace",
      fontSize: 13,
      padding: "12px 16px",
      outline: "none",
      resize: "vertical",
      minHeight: 160,
      lineHeight: 1.6,
      boxSizing: "border-box",
    },
    btn: {
      background: "linear-gradient(135deg, #1d4ed8, #4a9eff)",
      color: "#fff",
      border: "none",
      borderRadius: 8,
      padding: "14px 36px",
      fontSize: 13,
      fontWeight: 700,
      letterSpacing: "0.15em",
      cursor: "pointer",
      fontFamily: "'IBM Plex Mono', monospace",
      transition: "opacity 0.2s, transform 0.1s",
      textTransform: "uppercase",
    },
    btnClear: {
      background: "transparent",
      color: "#64748b",
      border: "1px solid #1e293b",
      borderRadius: 8,
      padding: "14px 24px",
      fontSize: 13,
      fontWeight: 600,
      letterSpacing: "0.1em",
      cursor: "pointer",
      fontFamily: "'IBM Plex Mono', monospace",
      marginLeft: 12,
    },
    exBtn: {
      background: "#0f172a",
      border: "1px solid #1e293b",
      borderRadius: 6,
      color: "#94a3b8",
      fontSize: 12,
      padding: "6px 14px",
      cursor: "pointer",
      fontFamily: "'IBM Plex Mono', monospace",
      transition: "border-color 0.2s, color 0.2s",
      marginRight: 8,
      marginBottom: 8,
    },
    sectionTitle: {
      fontSize: 11,
      letterSpacing: "0.25em",
      color: "#64748b",
      textTransform: "uppercase",
      fontWeight: 700,
      marginBottom: 16,
    },
  };

  // ── Result Card ─────────────────────────────────────────────────────────────
  const ResultCard = () => {
    if (!result) return null;
    const isPhishing = result.verdict === "PHISHING";
    const borderColor = isPhishing ? "#ff2d2d" : "#00c853";
    const pct = Math.round(result.phishing_prob * 100);

    return (
      <div ref={resultRef} style={{
        ...s.card,
        border: `1px solid ${borderColor}44`,
        boxShadow: `0 0 40px ${borderColor}22`,
        animation: "fadeIn 0.4s ease"
      }}>
        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", gap: 24, marginBottom: 24 }}>
          <ShieldIcon verdict={result.verdict} spinning={false} />
          <div>
            <div style={{
              fontSize: "clamp(22px,4vw,32px)",
              fontWeight: 900,
              color: borderColor,
              letterSpacing: "0.05em",
              lineHeight: 1,
            }}>
              {isPhishing ? "⚠ PHISHING DETECTED" : "✓ EMAIL IS SAFE"}
            </div>
            <div style={{ color: "#64748b", fontSize: 13, marginTop: 6 }}>
              Risk Level:&nbsp;
              <span style={{
                background: borderColor,
                color: "#fff",
                padding: "2px 10px",
                borderRadius: 99,
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: "0.1em"
              }}>
                {result.risk_level}
              </span>
              &nbsp;&nbsp;|&nbsp;&nbsp;
              Analyzed in {result.elapsed_ms}ms
            </div>
          </div>
        </div>

        {/* Prob bar */}
        <ProbBar prob={result.phishing_prob} />

        {/* Stats grid */}
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 12,
          marginTop: 20
        }}>
          {[
            { label: "Phishing Prob", value: `${pct}%`,
              color: pct >= 50 ? "#ff2d2d" : "#00c853" },
            { label: "Confidence",   value: `${Math.round(result.confidence * 100)}%`,
              color: "#4a9eff" },
            { label: "Verdict",      value: result.verdict,
              color: isPhishing ? "#ff2d2d" : "#00c853" },
          ].map(({ label, value, color }) => (
            <div key={label} style={{
              background: "#0f172a",
              border: "1px solid #1e293b",
              borderRadius: 10,
              padding: "16px",
              textAlign: "center"
            }}>
              <div style={{ fontSize: 11, color: "#64748b",
                            letterSpacing: "0.15em", marginBottom: 6 }}>
                {label.toUpperCase()}
              </div>
              <div style={{ fontSize: 22, fontWeight: 800, color }}>{value}</div>
            </div>
          ))}
        </div>

        {/* Warning message */}
        {isPhishing && (
          <div style={{
            marginTop: 20,
            background: "#ff2d2d11",
            border: "1px solid #ff2d2d33",
            borderRadius: 8,
            padding: "14px 18px",
            fontSize: 13,
            color: "#fca5a5",
            lineHeight: 1.6,
          }}>
            ⚠️ <strong>Warning:</strong> This email shows characteristics of a phishing attack.
            Do not click any links, do not provide personal information, and report this email
            to your security team.
          </div>
        )}
        {!isPhishing && (
          <div style={{
            marginTop: 20,
            background: "#00c85311",
            border: "1px solid #00c85333",
            borderRadius: 8,
            padding: "14px 18px",
            fontSize: 13,
            color: "#86efac",
            lineHeight: 1.6,
          }}>
            ✅ <strong>Safe:</strong> This email appears to be legitimate. Always stay cautious
            with unexpected links or attachments even in safe emails.
          </div>
        )}
      </div>
    );
  };

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div style={s.page}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; margin: 0; padding: 0; }
        @keyframes pulse {
          0%,100% { transform: scale(1); }
          50%      { transform: scale(1.06); }
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to   { transform: rotate(360deg); }
        }
        @keyframes fadeIn {
          from { opacity: 0; transform: translateY(16px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        input:focus, textarea:focus {
          border-color: #4a9eff !important;
          box-shadow: 0 0 0 3px #4a9eff22;
        }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #0f172a; }
        ::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 99px; }
      `}</style>

      {/* ── Header ── */}
      <header style={s.header}>
        <div style={{ display: "flex", alignItems: "center",
                      justifyContent: "center", gap: 14 }}>
          <ShieldIcon verdict={null} spinning={loading} />
          <div>
            <h1 style={s.headerTitle}>PHISHING DETECTOR</h1>
            <p style={s.headerSub}>BiLSTM · Deep Learning · NLP</p>
          </div>
        </div>
      </header>

      <main style={s.main}>

        {/* ── Quick Examples ── */}
        <div style={{ marginBottom: 20 }}>
          <p style={s.sectionTitle}>Quick Examples</p>
          <div style={{ display: "flex", flexWrap: "wrap" }}>
            {EXAMPLES.map(ex => (
              <button key={ex.label} style={s.exBtn}
                onMouseEnter={e => {
                  e.target.style.borderColor = "#4a9eff";
                  e.target.style.color = "#4a9eff";
                }}
                onMouseLeave={e => {
                  e.target.style.borderColor = "#1e293b";
                  e.target.style.color = "#94a3b8";
                }}
                onClick={() => loadExample(ex)}>
                {ex.label}
              </button>
            ))}
          </div>
        </div>

        {/* ── Input Card ── */}
        <div style={s.card}>
          <p style={s.sectionTitle}>Analyze Email</p>

          {/* Subject */}
          <div style={{ marginBottom: 18 }}>
            <label style={s.label}>Subject Line</label>
            <input
              style={s.input}
              placeholder="Enter email subject..."
              value={subject}
              onChange={e => setSubject(e.target.value)}
            />
          </div>

          {/* Body */}
          <div style={{ marginBottom: 24 }}>
            <label style={s.label}>Email Body</label>
            <textarea
              style={s.textarea}
              placeholder="Paste the full email body here..."
              value={body}
              onChange={e => setBody(e.target.value)}
            />
          </div>

          {/* Buttons */}
          <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <button style={{
                ...s.btn,
                opacity: loading || (!subject.trim() && !body.trim()) ? 0.5 : 1
              }}
              disabled={loading || (!subject.trim() && !body.trim())}
              onClick={analyze}
              onMouseEnter={e => e.target.style.opacity = "0.85"}
              onMouseLeave={e => e.target.style.opacity = "1"}
            >
              {loading ? "⏳ ANALYZING..." : "🔍 ANALYZE EMAIL"}
            </button>
            <button style={s.btnClear} onClick={clear}>CLEAR</button>
            <span style={{ fontSize: 12, color: "#475569", marginLeft: 8 }}>
              {body.length > 0 ? `${body.length} chars` : ""}
            </span>
          </div>

          {/* Error */}
          {error && (
            <div style={{
              marginTop: 16,
              background: "#ff2d2d11",
              border: "1px solid #ff2d2d44",
              borderRadius: 8,
              padding: "12px 16px",
              color: "#fca5a5",
              fontSize: 13,
            }}>
              ❌ {error}
            </div>
          )}
        </div>

        {/* ── Result ── */}
        <ResultCard />

        {/* ── History ── */}
        {history.length > 0 && (
          <div style={s.card}>
            <p style={s.sectionTitle}>Recent Analyses</p>
            <div>
              {history.map((h, i) => (
                <div key={i} style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  padding: "10px 0",
                  borderBottom: i < history.length - 1 ? "1px solid #1e293b" : "none",
                  fontSize: 13,
                }}>
                  <span style={{
                    color: h.verdict === "PHISHING" ? "#ff2d2d" : "#00c853",
                    fontWeight: 700,
                    minWidth: 100
                  }}>
                    {h.verdict === "PHISHING" ? "⚠ PHISHING" : "✓ SAFE"}
                  </span>
                  <span style={{ color: "#94a3b8", flex: 1,
                                 overflow: "hidden", textOverflow: "ellipsis",
                                 whiteSpace: "nowrap", margin: "0 16px" }}>
                    {h.subject || "(no subject)"}
                  </span>
                  <span style={{ color: "#475569", minWidth: 50, textAlign: "right" }}>
                    {h.time}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ── Footer info ── */}
        <div style={{ textAlign: "center", color: "#334155", fontSize: 12,
                      letterSpacing: "0.1em", marginTop: 16 }}>
          BiLSTM · AUC 0.9988 · F1 99.09% · Trained on 76k emails
        </div>

      </main>
    </div>
  );
}