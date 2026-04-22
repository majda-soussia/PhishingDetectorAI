# backend/detector.py  — version avec model.pkl
import joblib
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')
model = joblib.load(MODEL_PATH)   # chargé une seule fois au démarrage

def predict(text: str) -> dict:
    proba = model.predict_proba([text])[0]   # [prob_legit, prob_phishing]
    score = float(proba[1])
    label = "PHISHING" if score >= 0.5 else "LEGITIME"
    return {"score": round(score, 3), "label": label}