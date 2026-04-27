# =============================================================================
#  detector.py — Phishing Detection Core Logic
#  Compatible with TF 2.15 + .keras model format
# =============================================================================

# =============================================================================
#  detector.py — Phishing Detection Core Logic
# =============================================================================
import os, re, json, pickle, logging
import numpy as np

import nltk
nltk.download('stopwords', quiet=True)
from nltk.corpus import stopwords

import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL_DIR  = r'C:\Users\User\Desktop\projet_cyber\model\models'
MODEL_PATH = os.path.join(MODEL_DIR, 'bilstm_phishing_best.keras')
TOK_PATH   = os.path.join(MODEL_DIR, 'tokenizer.pkl')
CFG_PATH   = os.path.join(MODEL_DIR, 'config.json')

# ── Paths — hardcoded absolute path ──────────────────────────────────────────
MODEL_DIR = r'C:\Users\User\Desktop\projet_cyber\model\models'

# Model file: try .keras first, fallback to .h5
if os.path.exists(os.path.join(MODEL_DIR, 'bilstm_phishing_best.keras')):
    MODEL_PATH = os.path.join(MODEL_DIR, 'bilstm_phishing_best.keras')
elif os.path.exists(os.path.join(MODEL_DIR, 'bilstm_phishing_best.h5')):
    MODEL_PATH = os.path.join(MODEL_DIR, 'bilstm_phishing_best.h5')
else:
    MODEL_PATH = os.path.join(MODEL_DIR, 'bilstm_phishing_best.keras')  # will raise clear error

TOK_PATH = os.path.join(MODEL_DIR, 'tokenizer.pkl')
CFG_PATH = os.path.join(MODEL_DIR, 'config.json')

logger.info(f"Model path : {MODEL_PATH}")
logger.info(f"Token path : {TOK_PATH}")
logger.info(f"Config path: {CFG_PATH}")

# ── Stopwords ─────────────────────────────────────────────────────────────────
STOPWORDS  = set(stopwords.words('english'))
KEEP_WORDS = {'not', 'no', 'free', 'win', 'won', 'claim', 'urgent', 'verify'}
STOP_CLEAN = STOPWORDS - KEEP_WORDS

# ── Globals ───────────────────────────────────────────────────────────────────
_model     = None
_tokenizer = None
_config    = None


def _load_artifacts():
    global _model, _tokenizer, _config

    # Check all files exist first
    for path, name in [(MODEL_PATH, 'model file'),
                       (TOK_PATH,   'tokenizer.pkl'),
                       (CFG_PATH,   'config.json')]:
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"\n❌ Missing: {name}"
                f"\n   Expected: {path}"
                f"\n   Run partA_train.py first!"
            )

    # Load model with safe_mode=False to allow custom objects
    logger.info(f"📦 Loading model from: {os.path.basename(MODEL_PATH)}")
    try:
        _model = load_model(MODEL_PATH, compile=False)
        # Recompile with same settings used in training
        _model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        raise

    # Load tokenizer
    with open(TOK_PATH, 'rb') as f:
        _tokenizer = pickle.load(f)

    # Load config
    with open(CFG_PATH) as f:
        _config = json.load(f)

    logger.info(f"✅ Model ready | MAX_LEN={_config['MAX_LEN']} | Threshold={_config['THRESHOLD']}")


def get_model():
    if _model is None:
        _load_artifacts()
    return _model, _tokenizer, _config


# ── Text Preprocessing ────────────────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    """Exact same pipeline used during training."""
    if not isinstance(text, str):
        return ''
    text = text.lower()
    text = re.sub(r'http\S+|www\.\S+', ' urltoken ', text)
    text = re.sub(r'&[a-z]+;', ' ', text)
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    tokens = [t for t in text.split() if t not in STOP_CLEAN and len(t) > 1]
    return ' '.join(tokens)


# ── Predict ───────────────────────────────────────────────────────────────────
def predict(subject: str, body: str) -> dict:
    """Classify an email as phishing or legitimate."""
    model, tokenizer, config = get_model()

    max_len   = config['MAX_LEN']
    threshold = config.get('THRESHOLD', 0.5)

    clean = preprocess_text((subject or '') + ' ' + (body or ''))

    if not clean.strip():
        return {
            'verdict': 'LEGITIMATE', 'phishing_prob': 0.0,
            'confidence': 1.0, 'label': 0, 'risk_level': 'LOW'
        }

    seq    = tokenizer.texts_to_sequences([clean])
    padded = pad_sequences(seq, maxlen=max_len, padding='post', truncating='post')

    prob  = float(model.predict(padded, verbose=0)[0][0])
    label = 1 if prob >= threshold else 0
    risk  = 'HIGH' if prob >= 0.85 else ('MEDIUM' if prob >= 0.50 else 'LOW')

    return {
        'verdict':       'PHISHING' if label == 1 else 'LEGITIMATE',
        'phishing_prob': round(prob, 4),
        'confidence':    round(prob if label == 1 else 1 - prob, 4),
        'label':         label,
        'risk_level':    risk
    }