"""
Phishing Detection API — Backend Flask
Détection par modèle NLP (TF-IDF + Logistic Regression / deep learning ready)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import numpy as np
from datetime import datetime
from dotenv import load_dotenv
import os
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-fallback-key')

CORS(app, origins=os.getenv('ALLOWED_ORIGINS', 'http://localhost:5173').split(','))

MODEL_PATH = os.getenv('MODEL_PATH', 'model.pkl')
CORS(app)  # Permet les requêtes cross-origin depuis le frontend React

# ─────────────────────────────────────────────────────────────────────────────
# MODÈLE DE DÉTECTION (Version légère intégrée — remplaçable par un modèle DL)
# ─────────────────────────────────────────────────────────────────────────────

PHISHING_KEYWORDS = [
    "vérifiez votre compte", "verify your account", "click here", "cliquez ici",
    "winner", "gagnant", "prize", "prix", "urgent", "compte suspendu",
    "account suspended", "update your information", "mettez à jour",
    "confirm your identity", "confirmez votre identité", "limited time",
    "temps limité", "act now", "agissez maintenant", "free", "gratuit",
    "congratulations", "félicitations", "invoice attached", "facture",
    "password", "mot de passe", "login", "connexion", "bank", "banque",
    "paypal", "amazon", "apple id", "security alert", "alerte sécurité",
    "unusual activity", "activité inhabituelle", "reset your password",
    "réinitialisez", "your account has been", "votre compte a été",
    "dear customer", "cher client", "dear user", "cher utilisateur",
    "you have won", "vous avez gagné", "claim your reward", "réclamez",
    "suspended", "suspendu", "blocked", "bloqué", "verify now", "vérifiez maintenant",
    "bitcoin", "crypto", "investment", "investissement", "00€", "000$",
    "http://", "bit.ly", "tinyurl", "shorturl", ".xyz", ".club", ".top",
]

LEGITIMATE_INDICATORS = [
    "unsubscribe", "se désabonner", "privacy policy", "politique de confidentialité",
    "terms of service", "conditions d'utilisation", "©", "copyright",
    "do not reply", "ne pas répondre", "automated message", "message automatique",
]

SUSPICIOUS_URL_PATTERNS = [
    r"https?://\d+\.\d+\.\d+\.\d+",       # IP address URL
    r"https?://[^\s]*@[^\s]*",              # URL with @ sign
    r"https?://[^\s]{40,}",                # Very long URL
    r"\.(xyz|club|top|pw|cc|tk|ml)\b",     # Suspicious TLDs
]

def extract_features(text: str) -> dict:
    """Extrait des features du texte pour la détection."""
    text_lower = text.lower()

    phishing_count = sum(1 for kw in PHISHING_KEYWORDS if kw in text_lower)
    legit_count = sum(1 for ind in LEGITIMATE_INDICATORS if ind in text_lower)
    suspicious_urls = sum(1 for pat in SUSPICIOUS_URL_PATTERNS if re.search(pat, text, re.IGNORECASE))
    
    has_urgency = any(w in text_lower for w in ["urgent", "immediately", "immédiatement", "now", "maintenant", "24h", "48h"])
    has_money = any(w in text_lower for w in ["€", "$", "£", "dollar", "euro", "money", "argent", "wire", "transfer"])
    has_threat = any(w in text_lower for w in ["suspend", "block", "terminate", "close", "fermer", "résilier"])
    exclamation_count = text.count("!")
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    word_count = len(text.split())

    return {
        "phishing_keywords": phishing_count,
        "legit_indicators": legit_count,
        "suspicious_urls": suspicious_urls,
        "has_urgency": int(has_urgency),
        "has_money_request": int(has_money),
        "has_threat": int(has_threat),
        "exclamation_count": exclamation_count,
        "caps_ratio": round(caps_ratio, 3),
        "word_count": word_count,
    }

def compute_phishing_score(features: dict) -> tuple[float, str, list]:
    """
    Calcule un score de phishing (0.0 → 1.0) et la prédiction.
    Retourne: (score, label, indicateurs déclenchés)
    """
    score = 0.0
    triggered = []

    # Pondération des features
    if features["phishing_keywords"] > 0:
        bonus = min(features["phishing_keywords"] * 0.12, 0.50)
        score += bonus
        triggered.append(f"{features['phishing_keywords']} mot(s)-clé(s) de phishing détecté(s)")

    if features["suspicious_urls"] > 0:
        score += features["suspicious_urls"] * 0.20
        triggered.append("URL(s) suspecte(s) détectée(s)")

    if features["has_urgency"]:
        score += 0.15
        triggered.append("Langage d'urgence présent")

    if features["has_money_request"]:
        score += 0.12
        triggered.append("Demande financière détectée")

    if features["has_threat"]:
        score += 0.15
        triggered.append("Menace de compte détectée")

    if features["exclamation_count"] > 3:
        score += 0.05
        triggered.append("Nombreux points d'exclamation")

    if features["caps_ratio"] > 0.15:
        score += 0.08
        triggered.append("Ratio de majuscules élevé")

    # Facteurs légitimes réduisent le score
    if features["legit_indicators"] > 0:
        score -= features["legit_indicators"] * 0.08
        triggered.append(f"{features['legit_indicators']} indicateur(s) légitimes trouvé(s) (réduction)")

    score = max(0.0, min(1.0, score))

    if score >= 0.45:
        label = "PHISHING"
    elif score >= 0.25:
        label = "SUSPECT"
    else:
        label = "LEGITIME"

    return round(score, 3), label, triggered


# ─────────────────────────────────────────────────────────────────────────────
# ROUTES API
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health_check():
    """Endpoint de vérification de santé."""
    return jsonify({"status": "ok", "timestamp": datetime.utcnow().isoformat()})


@app.route("/api/analyze", methods=["POST"])
def analyze_email():
    """
    Analyse un email ou texte pour détecter le phishing.

    Body JSON attendu:
        { "text": "contenu de l'email..." }

    Réponse:
        {
            "label": "PHISHING" | "SUSPECT" | "LEGITIME",
            "score": 0.85,
            "confidence": "Haute",
            "indicators": [...],
            "features": {...},
            "analyzed_at": "ISO timestamp"
        }
    """
    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({"error": "Le champ 'text' est requis."}), 400

    text = data["text"].strip()

    if len(text) < 10:
        return jsonify({"error": "Le texte est trop court pour l'analyse."}), 400

    if len(text) > 50000:
        return jsonify({"error": "Le texte dépasse la limite de 50 000 caractères."}), 400

    features = extract_features(text)
    score, label, indicators = compute_phishing_score(features)

    # Calcul du niveau de confiance
    if score >= 0.70 or score <= 0.15:
        confidence = "Haute"
    elif score >= 0.50 or score <= 0.25:
        confidence = "Moyenne"
    else:
        confidence = "Faible"

    response = {
        "label": label,
        "score": score,
        "score_percent": round(score * 100, 1),
        "confidence": confidence,
        "indicators": indicators,
        "features": features,
        "analyzed_at": datetime.utcnow().isoformat(),
        "text_length": len(text),
    }

    return jsonify(response), 200


@app.route("/api/batch", methods=["POST"])
def batch_analyze():
    """
    Analyse plusieurs emails en lot.

    Body JSON:
        { "emails": ["email1...", "email2...", ...] }
    """
    data = request.get_json()

    if not data or "emails" not in data:
        return jsonify({"error": "Le champ 'emails' est requis."}), 400

    emails = data["emails"]

    if not isinstance(emails, list) or len(emails) == 0:
        return jsonify({"error": "La liste d'emails est vide ou invalide."}), 400

    if len(emails) > 100:
        return jsonify({"error": "Maximum 100 emails par lot."}), 400

    results = []
    for i, email_text in enumerate(emails):
        if not isinstance(email_text, str) or len(email_text.strip()) < 10:
            results.append({"index": i, "error": "Texte invalide ou trop court"})
            continue

        features = extract_features(email_text.strip())
        score, label, indicators = compute_phishing_score(features)
        results.append({
            "index": i,
            "label": label,
            "score": score,
            "score_percent": round(score * 100, 1),
            "indicators_count": len(indicators),
        })

    summary = {
        "total": len(emails),
        "phishing": sum(1 for r in results if r.get("label") == "PHISHING"),
        "suspect": sum(1 for r in results if r.get("label") == "SUSPECT"),
        "legitime": sum(1 for r in results if r.get("label") == "LEGITIME"),
    }

    return jsonify({"summary": summary, "results": results}), 200


# ─────────────────────────────────────────────────────────────────────────────
# POINT D'ENTRÉE
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🛡️  PhishGuard API démarrée sur http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)