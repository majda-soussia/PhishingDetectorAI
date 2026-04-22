import { useState, useCallback } from "react";

const API_URL = "http://localhost:5000/api/analyze";

const SAMPLE_PHISHING = `De: service@paypal-secure-verify.xyz
Objet: URGENT : Votre compte PayPal a été suspendu !

Cher client,

Nous avons détecté une activité inhabituelle sur votre compte. Votre accès a été temporairement bloqué pour votre sécurité.

Vous devez VÉRIFIER VOTRE IDENTITÉ dans les 24 heures pour éviter la fermeture définitive de votre compte.

Cliquez ici : http://paypal-account-verify.xyz/login?token=abc123

Agissez MAINTENANT ou votre compte sera suspendu définitivement !!! 

L'équipe de sécurité PayPal`;

const SAMPLE_LEGIT = `De: newsletter@medium.com
Objet: Vos recommandations hebdomadaires de lecture

Bonjour,

Voici une sélection d'articles recommandés pour vous cette semaine, basée sur vos intérêts.

- Introduction à la programmation fonctionnelle
- Les tendances UX/UI en 2024
- Comment optimiser ses requêtes SQL

Bonne lecture !

© 2024 Medium. Tous droits réservés.
Pour vous désabonner, cliquez ici. Politique de confidentialité.`;

const LABEL_CONFIG = {
  PHISHING: {
    color: "#D14343",
    bg: "#FFF0F0",
    border: "#F5C0C0",
    badge: "#B23232",
    icon: "⚠",
    title: "Phishing détecté",
    desc: "Ce message présente de forts indicateurs d'une tentative de phishing.",
  },
  SUSPECT: {
    color: "#B26A00",
    bg: "#FFFBF0",
    border: "#FAD07A",
    badge: "#8A5200",
    icon: "?",
    title: "Message suspect",
    desc: "Ce message contient des éléments suspects. Soyez prudent.",
  },
  LEGITIME: {
    color: "#1A7A4A",
    bg: "#F0FAF4",
    border: "#A3D9BA",
    badge: "#155C39",
    icon: "✓",
    title: "Message légitime",
    desc: "Ce message ne présente pas de signes évidents de phishing.",
  },
};

function ScoreBar({ score }) {
  const pct = Math.round(score * 100);
  const color = score >= 0.45 ? "#D14343" : score >= 0.25 ? "#C97A00" : "#1A7A4A";
  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
        <span style={{ fontSize: 12, color: "#6B7280", fontFamily: "monospace" }}>Score de risque</span>
        <span style={{ fontSize: 13, fontWeight: 600, color, fontFamily: "monospace" }}>{pct}%</span>
      </div>
      <div style={{ height: 6, background: "#F0EDE8", borderRadius: 99, overflow: "hidden" }}>
        <div
          style={{
            height: "100%",
            width: `${pct}%`,
            background: color,
            borderRadius: 99,
            transition: "width 0.8s cubic-bezier(0.16,1,0.3,1)",
          }}
        />
      </div>
    </div>
  );
}

function FeatureRow({ label, value, highlight }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "6px 0",
        borderBottom: "0.5px solid #F0EDE8",
      }}
    >
      <span style={{ fontSize: 12, color: "#6B7280" }}>{label}</span>
      <span
        style={{
          fontSize: 12,
          fontWeight: 600,
          fontFamily: "monospace",
          color: highlight ? "#C14343" : "#374151",
        }}
      >
        {value}
      </span>
    </div>
  );
}

function ResultCard({ result }) {
  const cfg = LABEL_CONFIG[result.label];
  return (
    <div
      style={{
        border: `1.5px solid ${cfg.border}`,
        borderRadius: 14,
        background: cfg.bg,
        overflow: "hidden",
        animation: "slideUp 0.4s cubic-bezier(0.16,1,0.3,1)",
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 14,
          padding: "18px 22px",
          borderBottom: `1px solid ${cfg.border}`,
        }}
      >
        <div
          style={{
            width: 42,
            height: 42,
            borderRadius: "50%",
            background: cfg.color,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
            fontSize: 20,
            fontWeight: 700,
            flexShrink: 0,
          }}
        >
          {cfg.icon}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 3 }}>
            <span style={{ fontSize: 17, fontWeight: 700, color: cfg.color, fontFamily: "'Playfair Display', Georgia, serif" }}>
              {cfg.title}
            </span>
            <span
              style={{
                fontSize: 11,
                fontWeight: 600,
                background: cfg.badge,
                color: "#fff",
                padding: "2px 9px",
                borderRadius: 99,
                letterSpacing: "0.05em",
                textTransform: "uppercase",
              }}
            >
              {result.label}
            </span>
          </div>
          <p style={{ fontSize: 13, color: "#6B7280", margin: 0 }}>{cfg.desc}</p>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: 11, color: "#9CA3AF", marginBottom: 2 }}>Confiance</div>
          <div style={{ fontSize: 14, fontWeight: 600, color: cfg.color }}>{result.confidence}</div>
        </div>
      </div>

      {/* Score Bar */}
      <div style={{ padding: "16px 22px 0" }}>
        <ScoreBar score={result.score} />
      </div>

      {/* Grid 2 colonnes */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 0 }}>
        {/* Indicateurs déclenchés */}
        <div style={{ padding: "16px 22px", borderRight: `0.5px solid ${cfg.border}` }}>
          <div style={{ fontSize: 11, fontWeight: 600, color: "#9CA3AF", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 10 }}>
            Indicateurs détectés
          </div>
          {result.indicators.length === 0 ? (
            <p style={{ fontSize: 12, color: "#9CA3AF", margin: 0 }}>Aucun indicateur suspect.</p>
          ) : (
            result.indicators.map((ind, i) => (
              <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 7, marginBottom: 6 }}>
                <span style={{ fontSize: 11, color: cfg.color, marginTop: 1, flexShrink: 0 }}>●</span>
                <span style={{ fontSize: 12, color: "#374151", lineHeight: 1.4 }}>{ind}</span>
              </div>
            ))
          )}
        </div>

        {/* Features techniques */}
        <div style={{ padding: "16px 22px" }}>
          <div style={{ fontSize: 11, fontWeight: 600, color: "#9CA3AF", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 10 }}>
            Analyse technique
          </div>
          <FeatureRow label="Mots-clés phishing" value={result.features.phishing_keywords} highlight={result.features.phishing_keywords > 0} />
          <FeatureRow label="Indicateurs légitimes" value={result.features.legit_indicators} />
          <FeatureRow label="URLs suspectes" value={result.features.suspicious_urls} highlight={result.features.suspicious_urls > 0} />
          <FeatureRow label="Ratio majuscules" value={`${Math.round(result.features.caps_ratio * 100)}%`} highlight={result.features.caps_ratio > 0.15} />
          <FeatureRow label="Points d'exclamation" value={result.features.exclamation_count} highlight={result.features.exclamation_count > 3} />
          <FeatureRow label="Longueur (mots)" value={result.features.word_count} />
        </div>
      </div>

      {/* Footer */}
      <div style={{ padding: "10px 22px", borderTop: `0.5px solid ${cfg.border}`, background: "rgba(0,0,0,0.02)" }}>
        <span style={{ fontSize: 11, color: "#9CA3AF" }}>
          Analysé le {new Date(result.analyzed_at).toLocaleString("fr-FR")} · {result.text_length} caractères
        </span>
      </div>
    </div>
  );
}

export default function PhishingDetector() {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const analyze = useCallback(async () => {
    if (!text.trim() || loading) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Erreur serveur");
      setResult(data);
    } catch (err) {
      setError(err.message || "Impossible de contacter le serveur. Vérifiez que le backend est démarré.");
    } finally {
      setLoading(false);
    }
  }, [text, loading]);

  const charCount = text.length;
  const isValid = text.trim().length >= 10;

  return (
    <div style={{ fontFamily: "'DM Sans', system-ui, sans-serif", maxWidth: 780, margin: "0 auto", padding: "0 0 40px" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Playfair+Display:wght@700&display=swap');
        @keyframes slideUp { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:translateY(0); } }
        @keyframes spin { to { transform:rotate(360deg); } }
        textarea:focus { outline:none; border-color:#374151 !important; box-shadow: 0 0 0 3px rgba(55,65,81,0.08); }
        textarea::placeholder { color: #C4BFB8; }
      `}</style>

      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 11, marginBottom: 6 }}>
          <div style={{ width: 34, height: 34, borderRadius: 9, background: "#1C1917", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <span style={{ fontSize: 18 }}>🛡</span>
          </div>
          <h1 style={{ fontSize: 22, fontWeight: 700, color: "#111827", margin: 0, fontFamily: "'Playfair Display', Georgia, serif" }}>
            PhishGuard
          </h1>
          <span style={{ fontSize: 11, fontWeight: 600, background: "#111827", color: "#fff", padding: "3px 9px", borderRadius: 99, letterSpacing: "0.06em" }}>
            IA
          </span>
        </div>
        <p style={{ fontSize: 14, color: "#6B7280", margin: 0 }}>
          Analyse NLP temps réel pour détecter les tentatives de phishing dans vos emails.
        </p>
      </div>

      {/* Textarea */}
      <div style={{ marginBottom: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 7 }}>
          <label style={{ fontSize: 13, fontWeight: 600, color: "#374151", letterSpacing: "0.01em" }}>
            Contenu de l'email ou texte suspect
          </label>
          <span style={{ fontSize: 12, color: charCount > 45000 ? "#C14343" : "#9CA3AF", fontFamily: "monospace" }}>
            {charCount.toLocaleString()} / 50 000
          </span>
        </div>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Collez ici le contenu de l'email, le texte d'un SMS ou d'un message suspect..."
          rows={9}
          style={{
            width: "100%",
            padding: "14px 16px",
            border: "1.5px solid #E5E0DA",
            borderRadius: 12,
            fontSize: 13,
            lineHeight: 1.7,
            resize: "vertical",
            background: "#FAFAF9",
            color: "#1F2937",
            fontFamily: "inherit",
            boxSizing: "border-box",
            transition: "border-color 0.15s, box-shadow 0.15s",
          }}
        />
      </div>

      {/* Boutons sample + action */}
      <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginBottom: 20 }}>
        <button
          onClick={() => { setText(SAMPLE_PHISHING); setResult(null); setError(null); }}
          style={{
            fontSize: 12, padding: "7px 14px", border: "1px solid #F5C0C0", borderRadius: 8,
            background: "#FFF5F5", color: "#B23232", cursor: "pointer", fontFamily: "inherit", fontWeight: 500,
          }}
        >
          📧 Exemple phishing
        </button>
        <button
          onClick={() => { setText(SAMPLE_LEGIT); setResult(null); setError(null); }}
          style={{
            fontSize: 12, padding: "7px 14px", border: "1px solid #A3D9BA", borderRadius: 8,
            background: "#F0FAF5", color: "#155C39", cursor: "pointer", fontFamily: "inherit", fontWeight: 500,
          }}
        >
          📧 Exemple légitime
        </button>
        <button
          onClick={() => { setText(""); setResult(null); setError(null); }}
          style={{
            fontSize: 12, padding: "7px 14px", border: "1px solid #E5E0DA", borderRadius: 8,
            background: "#fff", color: "#6B7280", cursor: "pointer", fontFamily: "inherit",
          }}
        >
          ✕ Effacer
        </button>

        <div style={{ flex: 1 }} />

        <button
          onClick={analyze}
          disabled={!isValid || loading}
          style={{
            display: "flex", alignItems: "center", gap: 9,
            padding: "10px 24px", borderRadius: 10, border: "none",
            background: isValid && !loading ? "#111827" : "#D1D5DB",
            color: isValid && !loading ? "#fff" : "#9CA3AF",
            fontSize: 14, fontWeight: 600, cursor: isValid && !loading ? "pointer" : "default",
            fontFamily: "inherit", transition: "background 0.15s, transform 0.1s",
            transform: loading ? "none" : undefined,
          }}
        >
          {loading ? (
            <>
              <div style={{ width: 15, height: 15, border: "2px solid rgba(255,255,255,0.3)", borderTopColor: "#fff", borderRadius: "50%", animation: "spin 0.7s linear infinite" }} />
              Analyse en cours…
            </>
          ) : (
            <>🔍 Analyser</>
          )}
        </button>
      </div>

      {/* Erreur */}
      {error && (
        <div style={{ padding: "14px 18px", background: "#FFF0F0", border: "1px solid #F5C0C0", borderRadius: 10, color: "#B23232", fontSize: 13, marginBottom: 20 }}>
          <strong>Erreur :</strong> {error}
        </div>
      )}

      {/* Résultat */}
      {result && <ResultCard result={result} />}

      {/* Placeholder vide */}
      {!result && !error && !loading && (
        <div style={{ textAlign: "center", padding: "32px 0", color: "#C4BFB8", fontSize: 13 }}>
          <div style={{ fontSize: 36, marginBottom: 10, opacity: 0.4 }}>🛡</div>
          Entrez un texte et cliquez sur <strong style={{ color: "#9CA3AF" }}>Analyser</strong> pour obtenir une évaluation
        </div>
      )}
    </div>
  );
}