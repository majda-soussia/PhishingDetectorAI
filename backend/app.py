# =============================================================================
#  🛡️  app.py — Flask REST API for Phishing Detection
#  Run: python backend/app.py
# =============================================================================

from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import time

from detector import predict, get_model

# ── App Setup ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)   # allow React frontend on localhost:5173

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Pre-load model at startup (avoids cold start on first request) ────────────
logger.info("🚀 Pre-loading model at startup...")
try:
    get_model()
    logger.info("✅ Model ready!")
except Exception as e:
    logger.error(f"❌ Model loading failed: {e}")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/health', methods=['GET'])
def health():
    """Health check — confirms API is running."""
    return jsonify({
        'status':  'ok',
        'message': '🛡️ Phishing Detection API is running'
    })


@app.route('/predict', methods=['POST'])
def predict_route():
    """
    POST /predict
    Body: { "subject": "...", "body": "..." }
    Returns phishing prediction result.
    """
    start = time.time()

    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    subject = str(data.get('subject', '')).strip()
    body    = str(data.get('body',    '')).strip()

    if not subject and not body:
        return jsonify({'error': 'Provide at least subject or body'}), 400

    try:
        result = predict(subject, body)
        result['elapsed_ms'] = round((time.time() - start) * 1000, 1)

        logger.info(
            f"📧 [{result['verdict']}] "
            f"prob={result['phishing_prob']:.3f} | "
            f"{result['elapsed_ms']}ms | "
            f"subject='{subject[:50]}'"
        )
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Prediction error: {e}", exc_info=True)
        return jsonify({'error': 'Internal server error', 'detail': str(e)}), 500


@app.route('/predict/batch', methods=['POST'])
def predict_batch():
    """
    POST /predict/batch
    Body: { "emails": [{"subject": "...", "body": "..."}, ...] }
    Returns list of predictions (max 50).
    """
    data = request.get_json(force=True, silent=True)
    if not data or 'emails' not in data:
        return jsonify({'error': 'Provide {"emails": [...]}'}), 400

    emails = data['emails'][:50]   # cap at 50
    results = []

    for email in emails:
        subject = str(email.get('subject', '')).strip()
        body    = str(email.get('body',    '')).strip()
        try:
            result = predict(subject, body)
            results.append(result)
        except Exception as e:
            results.append({'error': str(e)})

    return jsonify({
        'count':   len(results),
        'results': results
    }), 200


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🛡️  Phishing Detection API")
    print("=" * 50)
    print("   URL      : http://localhost:5000")
    print("   Health   : http://localhost:5000/health")
    print("   Predict  : POST http://localhost:5000/predict")
    print("=" * 50 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=False)