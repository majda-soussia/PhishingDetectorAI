# =============================================================================
#  🛡️  PHISHING DETECTION — PART B: DETECTION & TESTING (BiLSTM)
#  VSCode version — run: python partB_detect.py
#  (Run partA_train.py first to generate the model files)
# =============================================================================

# ── 1. Imports ────────────────────────────────────────────────────────────────
import os, re, json, pickle, warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')          # non-interactive backend — saves PNGs without a display
import matplotlib.pyplot as plt
import seaborn as sns

import nltk
nltk.download('stopwords', quiet=True)
from nltk.corpus import stopwords
STOPWORDS = set(stopwords.words('english'))

from sklearn.metrics import (classification_report, confusion_matrix,
                              roc_auc_score, roc_curve, f1_score)

import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

# ── 2. Paths ──────────────────────────────────────────────────────────────────
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR = os.getcwd()

MODEL_DIR = os.path.join(BASE_DIR, 'models')

print("=" * 55)
print("🛡️  PHISHING DETECTION — PART B: DETECTION")
print("=" * 55)
print(f"📁 Model directory : {MODEL_DIR}")
print()

if not os.path.exists(MODEL_DIR):
    raise FileNotFoundError(
        f"\n❌ 'models/' folder not found at: {MODEL_DIR}"
        f"\n   Run partA_train.py first to generate model files!"
    )

# ── 3. Load Model, Tokenizer, Config ─────────────────────────────────────────
print("📦 Loading model, tokenizer & config...")

cfg_path = os.path.join(MODEL_DIR, 'config.json')
tok_path = os.path.join(MODEL_DIR, 'tokenizer.pkl')

for path, name in [(cfg_path, 'config.json'), (tok_path, 'tokenizer.pkl')]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"\n❌ Missing: {name}\n   Run partA_train.py first!")

with open(cfg_path) as f:
    config = json.load(f)

MAX_LEN   = config['MAX_LEN']
THRESHOLD = config['THRESHOLD']

# Support both .keras (new) and .h5 (legacy) model files
model_file = config.get('model_file', 'bilstm_phishing_best.keras')
model_path = os.path.join(MODEL_DIR, model_file)

# Fallback: if the stored filename doesn't exist, try the other format
if not os.path.exists(model_path):
    alt = model_path.replace('.keras', '.h5') if model_path.endswith('.keras') \
          else model_path.replace('.h5', '.keras')
    if os.path.exists(alt):
        model_path = alt
        print(f"   ℹ️  Using fallback model file: {os.path.basename(alt)}")
    else:
        raise FileNotFoundError(
            f"\n❌ Model file not found: {model_path}"
            f"\n   Run partA_train.py first!"
        )

model = load_model(model_path)

with open(tok_path, 'rb') as f:
    tokenizer = pickle.load(f)

print(f"   ✅ Model loaded    | MAX_LEN={MAX_LEN} | Threshold={THRESHOLD}")
model.summary()
print()

# ── 4. Load Test Set (saved by Part A) ───────────────────────────────────────
print("📂 Loading test set...")

X_test_pad = np.load(os.path.join(MODEL_DIR, 'X_test_pad.npy'))
y_test     = np.load(os.path.join(MODEL_DIR, 'y_test.npy'))
X_test_raw = np.load(os.path.join(MODEL_DIR, 'X_test.npy'), allow_pickle=True)

print(f"   X_test_pad : {X_test_pad.shape}")
print(f"   y_test     : {y_test.shape}  | phishing: {y_test.sum():,} ({y_test.mean()*100:.1f}%)")
print()

# ── 5. Evaluate on Test Set ───────────────────────────────────────────────────
print("🔍 Evaluating on test set...")
test_results = model.evaluate(X_test_pad, y_test, verbose=1)
metrics_dict = dict(zip(model.metrics_names, test_results))

test_loss = metrics_dict.get('loss', 0)
test_acc  = next((v for k,v in metrics_dict.items() if 'acc' in k), 0)
test_prec = next((v for k,v in metrics_dict.items() if 'prec' in k), 0)
test_rec  = next((v for k,v in metrics_dict.items() if 'rec' in k), 0)
test_auc  = next((v for k,v in metrics_dict.items() if 'auc' in k), 0)
f1 = 2 * (test_prec * test_rec) / (test_prec + test_rec + 1e-8)

print()
print("=" * 48)
print("📊  TEST SET RESULTS")
print("=" * 48)
print(f"  Loss        : {test_loss:.4f}")
print(f"  Accuracy    : {test_acc*100:.2f}%")
print(f"  Precision   : {test_prec*100:.2f}%")
print(f"  Recall      : {test_rec*100:.2f}%")
print(f"  F1-Score    : {f1*100:.2f}%")
print(f"  AUC-ROC     : {test_auc:.4f}")
print("=" * 48)
print()

# ── 6. Generate Predictions ───────────────────────────────────────────────────
print("🔮 Generating predictions on test set...")
y_prob = model.predict(X_test_pad, verbose=1).flatten()
y_pred = (y_prob >= THRESHOLD).astype(int)

# ── 7. Confusion Matrix + ROC Curve ──────────────────────────────────────────
cm = confusion_matrix(y_test, y_pred)
tn, fp, fn, tp = cm.ravel()

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Confusion Matrix
sns.heatmap(
    cm, annot=True, fmt='d', cmap='Blues', ax=axes[0],
    xticklabels=['Legitimate', 'Phishing'],
    yticklabels=['Legitimate', 'Phishing'],
    linewidths=1, linecolor='white', annot_kws={"size": 14}
)
axes[0].set_title('Confusion Matrix', fontsize=13, fontweight='bold')
axes[0].set_xlabel('Predicted Label')
axes[0].set_ylabel('True Label')
axes[0].text(
    0.5, -0.12,
    f'TN={tn:,}   FP={fp:,}   FN={fn:,}   TP={tp:,}',
    transform=axes[0].transAxes, ha='center', fontsize=10, color='gray'
)

# ROC Curve
fpr, tpr, _ = roc_curve(y_test, y_prob)
auc_score   = roc_auc_score(y_test, y_prob)

axes[1].plot(fpr, tpr, 'b-', linewidth=2.5, label=f'BiLSTM  (AUC = {auc_score:.4f})')
axes[1].plot([0, 1], [0, 1], 'r--', linewidth=1.5, label='Random classifier')
axes[1].fill_between(fpr, tpr, alpha=0.08, color='blue')
axes[1].set_title('ROC Curve', fontsize=13, fontweight='bold')
axes[1].set_xlabel('False Positive Rate')
axes[1].set_ylabel('True Positive Rate')
axes[1].legend(fontsize=11)
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
eval_plot = os.path.join(MODEL_DIR, 'evaluation_results.png')
plt.savefig(eval_plot, dpi=150, bbox_inches='tight')
plt.close()
print(f"   ✅ Saved → {eval_plot}")
print("   💡 Open the file in VSCode to view the plot.")

print("\n📋 Full Classification Report:")
print(classification_report(y_test, y_pred, target_names=['Legitimate', 'Phishing']))

print("🔐 Security Metrics:")
print(f"   False Alarm Rate (FP) : {fp/(fp+tn)*100:.2f}%  — legit emails wrongly blocked")
print(f"   Miss Rate        (FN) : {fn/(fn+tp)*100:.2f}%  — phishing emails that slipped through")
print()

# ── 8. Optimal Threshold ──────────────────────────────────────────────────────
print("🎚️  Finding optimal decision threshold...")
f1_scores    = []
thresh_range = np.arange(0.10, 0.90, 0.01)

for t in thresh_range:
    preds = (y_prob >= t).astype(int)
    f1_scores.append(f1_score(y_test, preds, zero_division=0))

best_thresh = thresh_range[np.argmax(f1_scores)]
best_f1     = max(f1_scores)

plt.figure(figsize=(9, 4))
plt.plot(thresh_range, f1_scores, 'b-', linewidth=2)
plt.axvline(x=best_thresh, color='red', linestyle='--',
            label=f'Best = {best_thresh:.2f}  (F1={best_f1:.4f})')
plt.axvline(x=0.5, color='gray', linestyle=':', label='Default = 0.50')
plt.title('F1-Score vs Classification Threshold', fontweight='bold')
plt.xlabel('Threshold')
plt.ylabel('F1-Score')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
thresh_plot = os.path.join(MODEL_DIR, 'threshold_optimization.png')
plt.savefig(thresh_plot, dpi=150, bbox_inches='tight')
plt.close()
print(f"   ✅ Best threshold : {best_thresh:.2f}  →  F1 = {best_f1:.4f}")
print(f"   ✅ Saved → {thresh_plot}")

THRESHOLD = best_thresh   # use optimal threshold from here on
print()

# ── 9. Predict Function ───────────────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    """Exact same pipeline used in Part A training."""
    if not isinstance(text, str):
        return ''
    text = text.lower()
    text = re.sub(r'http\S+|www\.\S+', ' urltoken ', text)
    text = re.sub(r'&[a-z]+;', ' ', text)
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    keep_words   = {'not', 'no', 'free', 'win', 'won', 'claim', 'urgent', 'verify'}
    custom_stops = STOPWORDS - keep_words
    tokens = [t for t in text.split() if t not in custom_stops and len(t) > 1]
    return ' '.join(tokens)


def predict_email(subject: str, body: str, threshold: float = None) -> dict:
    """
    Classify an email as phishing or legitimate.

    Args:
        subject   : Email subject line
        body      : Email body text
        threshold : Decision threshold (default = best threshold found above)

    Returns:
        dict with keys: verdict, label, phishing_prob, confidence
    """
    if threshold is None:
        threshold = THRESHOLD

    clean  = preprocess_text(subject + ' ' + body)
    seq    = tokenizer.texts_to_sequences([clean])
    padded = pad_sequences(seq, maxlen=MAX_LEN, padding='post', truncating='post')

    prob       = float(model.predict(padded, verbose=0)[0][0])
    label      = 1 if prob >= threshold else 0
    verdict    = '🚨 PHISHING'  if label == 1 else '✅ LEGITIMATE'
    confidence = prob           if label == 1 else 1 - prob

    return {
        'verdict':       verdict,
        'label':         label,
        'phishing_prob': prob,
        'confidence':    confidence
    }


def print_result(result: dict, subject: str, body: str) -> None:
    print()
    print("=" * 60)
    print(f"  SUBJECT  : {subject[:65]}")
    print(f"  BODY     : {body.strip()[:85]}...")
    print("-" * 60)
    print(f"  Verdict        : {result['verdict']}")
    print(f"  Phishing prob  : {result['phishing_prob']*100:.1f}%")
    print(f"  Confidence     : {result['confidence']*100:.1f}%")
    print("=" * 60)


# ── 10. Test on Custom Emails ─────────────────────────────────────────────────
print("\n\n🎯 DETECTION TEST — CUSTOM EMAILS")
print("=" * 60)

# Email 1: Obvious phishing
s1 = "URGENT: Verify your account immediately or it will be suspended!"
b1 = """
Dear Customer, your account has been compromised.
Click the link IMMEDIATELY to verify your identity and avoid permanent suspension:
http://secure-login-update.xyz/verify?token=abc123free
Failure to act within 24 hours will result in termination.
The Security Team
"""
print_result(predict_email(s1, b1), s1, b1)

# Email 2: Legitimate
s2 = "Meeting notes from yesterday's product review"
b2 = """
Hi team, please find below the notes from yesterday's product review meeting.
Key decisions: we will proceed with the Q3 roadmap as discussed.
Next meeting is scheduled for Thursday at 3pm in room B.
Best regards, Sarah
"""
print_result(predict_email(s2, b2), s2, b2)

# Email 3: Nigerian fraud
s3 = "CONFIDENTIAL BUSINESS PROPOSAL — $15.5 MILLION USD"
b3 = """
Dear Friend, I am DR. JAMES KOFI, senior official at the Central Bank of Nigeria.
I have a business proposal of $15.5 million USD requiring your assistance.
This transaction is 100% risk free. Reply with your bank details to proceed.
You will receive 40% of the total amount. Keep this strictly confidential.
"""
print_result(predict_email(s3, b3), s3, b3)

# Email 4: Fake parcel delivery
s4 = "Your package has been delayed — action required within 48h"
b4 = """
We attempted to deliver your package but were unable to complete the delivery.
Please visit our website urgently to reschedule your delivery:
http://track-parcel-now.info/redeliver?id=8834
Your package will be returned to sender after 48 hours if no action is taken.
"""
print_result(predict_email(s4, b4), s4, b4)

# Email 5: Fake bank alert
s5 = "Important: Unusual sign-in activity detected on your account"
b5 = """
We have detected unusual sign-in activity on your bank account.
To secure your account, please verify your identity immediately by clicking:
http://mybank-secure-verify.com/login?user=verify&token=9921x
If you do not verify within 12 hours, your account will be frozen.
Do not share this link. Your Bank Security Team.
"""
print_result(predict_email(s5, b5), s5, b5)

# Email 6: Edit this to test your own email!
print("\n✏️  TEST YOUR OWN EMAIL (edit s6 / b6 in the code):")
s6 = "Put your own email subject here"
b6 = "Put your own email body here to test the model."
print_result(predict_email(s6, b6), s6, b6)

# ── 11. Error Analysis ────────────────────────────────────────────────────────
print("\n\n🔬 ERROR ANALYSIS")
print("=" * 60)

results_df = pd.DataFrame({
    'text': X_test_raw,
    'true': y_test,
    'pred': y_pred,
    'prob': y_prob
})

fp_df = results_df[(results_df['true'] == 0) & (results_df['pred'] == 1)] \
            .sort_values('prob', ascending=False)
fn_df = results_df[(results_df['true'] == 1) & (results_df['pred'] == 0)] \
            .sort_values('prob', ascending=True)

print(f"❌ False Positives (legit → flagged as phishing) : {len(fp_df):,}")
print(f"❌ False Negatives (phishing → missed)           : {len(fn_df):,}")

print("\n--- TOP 3 FALSE POSITIVES (legit emails wrongly blocked) ---")
for _, row in fp_df.head(3).iterrows():
    print(f"\n  [Phishing score: {row['prob']*100:.1f}%]")
    print(f"  {str(row['text'])[:220]}...")

print("\n--- TOP 3 FALSE NEGATIVES (phishing emails that slipped through) ---")
for _, row in fn_df.head(3).iterrows():
    print(f"\n  [Phishing score: {row['prob']*100:.1f}%]")
    print(f"  {str(row['text'])[:220]}...")

# ── 12. Confidence Distribution Plot ─────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

for ax, (mask, title, color) in zip(axes, [
    (results_df['true'] == 1, 'Phishing Emails — Predicted Probability',   '#F44336'),
    (results_df['true'] == 0, 'Legitimate Emails — Predicted Probability', '#4CAF50')
]):
    ax.hist(results_df[mask]['prob'], bins=50, color=color,
            edgecolor='none', alpha=0.85)
    ax.axvline(x=THRESHOLD, color='black', linestyle='--',
               linewidth=1.5, label=f'Threshold = {THRESHOLD:.2f}')
    ax.set_title(title, fontweight='bold')
    ax.set_xlabel('Phishing Probability')
    ax.set_ylabel('Count')
    ax.legend()

plt.tight_layout()
conf_plot = os.path.join(MODEL_DIR, 'confidence_distribution.png')
plt.savefig(conf_plot, dpi=150, bbox_inches='tight')
plt.close()
print(f"\n✅ Saved → {conf_plot}")
print("   💡 Open the PNG files in the models/ folder to view all plots.")

# ── 13. Final Summary ─────────────────────────────────────────────────────────
print("\n" + "=" * 55)
print("🏁 PART B COMPLETE — FINAL SUMMARY")
print("=" * 55)
print(f"  Test Accuracy    : {test_acc*100:.2f}%")
print(f"  F1-Score         : {f1*100:.2f}%")
print(f"  AUC-ROC          : {auc_score:.4f}")
print(f"  Best Threshold   : {best_thresh:.2f}")
print(f"  False Alarm Rate : {fp/(fp+tn)*100:.2f}%")
print(f"  Miss Rate        : {fn/(fn+tp)*100:.2f}%")
print("=" * 55)
print("\n📁 Output files saved to:", MODEL_DIR)
print("   evaluation_results.png")
print("   threshold_optimization.png")
print("   confidence_distribution.png")
print("\n💡 Tip: Edit s6 / b6 at the bottom of this file")
print("        to test predict_email() on your own examples!")