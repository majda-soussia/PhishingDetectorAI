# =============================================================================
#  🛡️  PHISHING DETECTION — PART A: TRAINING (BiLSTM)
#  VSCode version — run: python partA_train.py
# =============================================================================
#
#  SETUP (run these ONCE in your terminal):
#
#    pip install tensorflow scikit-learn nltk tqdm matplotlib seaborn pandas numpy
#    python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt')"
#
#  FOLDER STRUCTURE (create this next to your .py files):
#
#    your_project/
#    ├── partA_train.py
#    ├── partB_detect.py
#    ├── data/
#    │   └── phishing_cleaned.csv   ← your dataset here
#    └── models/                    ← outputs saved here automatically
#
#  CSV FORMAT: must have a 'label' column (0 = legitimate, 1 = phishing)
#              and either a 'text' column OR both 'subject' + 'body' columns.
# =============================================================================

# ── 1. Imports ────────────────────────────────────────────────────────────────
import os, re, json, pickle, warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')          # non-interactive backend — works everywhere in VSCode
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm

import nltk
nltk.download('stopwords', quiet=True)
nltk.download('punkt',     quiet=True)
from nltk.corpus import stopwords
STOPWORDS = set(stopwords.words('english'))

from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (Embedding, Bidirectional, LSTM,
                                      Dense, Dropout, GlobalMaxPooling1D)
from tensorflow.keras.callbacks import (EarlyStopping, ModelCheckpoint,
                                         ReduceLROnPlateau)
from tensorflow.keras.regularizers import l2

# ── 2. Config ─────────────────────────────────────────────────────────────────
# Resolve BASE_DIR safely whether running as a script or interactively
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR = os.getcwd()

DATA_PATH  = os.path.join(BASE_DIR, 'data', 'phishing_cleaned.csv')
MODEL_DIR  = os.path.join(BASE_DIR, 'models')
os.makedirs(MODEL_DIR, exist_ok=True)

# Hyperparameters
VOCAB_SIZE   = 50_000
MAX_LEN      = 300
EMBED_DIM    = 128
LSTM_UNITS   = 128
DROPOUT_RATE = 0.4
L2_REG       = 1e-4
BATCH_SIZE   = 64
EPOCHS       = 20
THRESHOLD    = 0.5
SEED         = 42

np.random.seed(SEED)
tf.random.set_seed(SEED)

print("=" * 55)
print("🛡️  PHISHING DETECTION — PART A: TRAINING")
print("=" * 55)
print(f"✅ TensorFlow version : {tf.__version__}")
print(f"✅ GPU available      : {bool(tf.config.list_physical_devices('GPU'))}")
print(f"📁 Data path          : {DATA_PATH}")
print(f"📁 Model directory    : {MODEL_DIR}")
print()

# ── 3. Load Data ──────────────────────────────────────────────────────────────
print("📂 Loading data...")

if not os.path.exists(DATA_PATH):
    raise FileNotFoundError(
        f"\n❌ File not found: {DATA_PATH}"
        f"\n   Create a 'data/' folder next to this script"
        f"\n   and place phishing_cleaned.csv inside it."
        f"\n   The CSV must contain:"
        f"\n     • a 'label' column  (0 = legitimate, 1 = phishing)"
        f"\n     • a 'text' column  OR  both 'subject' and 'body' columns"
    )

df = pd.read_csv(DATA_PATH)
print(f"   Shape   : {df.shape}")
print(f"   Columns : {list(df.columns)}")

if 'label' not in df.columns:
    raise ValueError("❌ CSV must contain a 'label' column (0 = legitimate, 1 = phishing).")

print(f"   Labels  :\n{df['label'].value_counts()}")
print()

# ── 4. NLP Preprocessing ──────────────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    """Full NLP pipeline: clean → normalize → remove stopwords."""
    if not isinstance(text, str):
        return ''
    text = text.lower()
    text = re.sub(r'http\S+|www\.\S+', ' urltoken ', text)   # URLs = phishing signal
    text = re.sub(r'&[a-z]+;', ' ', text)                    # HTML entities
    text = re.sub(r'[^a-z0-9\s]', ' ', text)                 # keep letters & digits
    keep_words   = {'not', 'no', 'free', 'win', 'won', 'claim', 'urgent', 'verify'}
    custom_stops = STOPWORDS - keep_words
    tokens = [t for t in text.split() if t not in custom_stops and len(t) > 1]
    return ' '.join(tokens)


print("🔄 Preprocessing text (may take a few minutes)...")
tqdm.pandas(desc="Preprocessing")

if 'text' in df.columns:
    df['text_clean'] = df['text'].progress_apply(preprocess_text)
elif 'subject' in df.columns and 'body' in df.columns:
    combined = df['subject'].fillna('') + ' ' + df['body'].fillna('')
    df['text_clean'] = combined.progress_apply(preprocess_text)
else:
    raise ValueError(
        "❌ CSV must have a 'text' column OR both 'subject' and 'body' columns."
    )

df = df[df['text_clean'].str.len() > 5].reset_index(drop=True)
print(f"   ✅ Done. Remaining rows: {len(df):,}")
print()

# ── 5. Train / Val / Test Split ───────────────────────────────────────────────
print("✂️  Splitting dataset  (70% train | 15% val | 15% test) ...")
X = df['text_clean'].values
y = df['label'].values

X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.30, random_state=SEED, stratify=y
)
X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, random_state=SEED, stratify=y_temp
)

print(f"   Train : {len(X_train):>7,}  | phishing: {y_train.sum():,}  ({y_train.mean()*100:.1f}%)")
print(f"   Val   : {len(X_val):>7,}  | phishing: {y_val.sum():,}  ({y_val.mean()*100:.1f}%)")
print(f"   Test  : {len(X_test):>7,}  | phishing: {y_test.sum():,}  ({y_test.mean()*100:.1f}%)")

np.save(os.path.join(MODEL_DIR, 'X_test.npy'), X_test)
np.save(os.path.join(MODEL_DIR, 'y_test.npy'), y_test)
print("   ✅ Raw test set saved for Part B")
print()

# ── 6. Tokenization & Padding ─────────────────────────────────────────────────
print("🔤 Tokenizing (fit on TRAIN ONLY — no data leakage)...")

tokenizer = Tokenizer(num_words=VOCAB_SIZE, oov_token='<OOV>')
tokenizer.fit_on_texts(X_train)

X_train_pad = pad_sequences(tokenizer.texts_to_sequences(X_train),
                             maxlen=MAX_LEN, padding='post', truncating='post')
X_val_pad   = pad_sequences(tokenizer.texts_to_sequences(X_val),
                             maxlen=MAX_LEN, padding='post', truncating='post')
X_test_pad  = pad_sequences(tokenizer.texts_to_sequences(X_test),
                             maxlen=MAX_LEN, padding='post', truncating='post')

np.save(os.path.join(MODEL_DIR, 'X_test_pad.npy'), X_test_pad)

with open(os.path.join(MODEL_DIR, 'tokenizer.pkl'), 'wb') as f:
    pickle.dump(tokenizer, f)

print(f"   Actual vocab size : {len(tokenizer.word_index)+1:,}")
print(f"   X_train_pad shape : {X_train_pad.shape}")
print(f"   ✅ Tokenizer saved → {MODEL_DIR}/tokenizer.pkl")
print()

# ── 7. Build BiLSTM Model ─────────────────────────────────────────────────────
print("🏗️  Building BiLSTM model...")

actual_vocab = min(len(tokenizer.word_index) + 1, VOCAB_SIZE) + 1

model = Sequential([
    # 1. Embedding: maps word index → dense vector
    Embedding(
        input_dim    = actual_vocab,
        output_dim   = EMBED_DIM,
        input_length = MAX_LEN,
        name         = 'embedding'
    ),
    # 2. BiLSTM 1: reads text forward AND backward
    Bidirectional(LSTM(
        LSTM_UNITS,
        return_sequences  = True,
        kernel_regularizer= l2(L2_REG),
        recurrent_dropout = 0.1
    ), name='bilstm_1'),
    Dropout(DROPOUT_RATE, name='dropout_1'),

    # 3. BiLSTM 2: deeper representation
    Bidirectional(LSTM(
        LSTM_UNITS // 2,
        return_sequences  = True,
        kernel_regularizer= l2(L2_REG)
    ), name='bilstm_2'),
    Dropout(DROPOUT_RATE, name='dropout_2'),

    # 4. GlobalMaxPool: keep the most important feature across all timesteps
    GlobalMaxPooling1D(name='global_max_pool'),

    # 5. Dense classifier
    Dense(64, activation='relu',
          kernel_regularizer=l2(L2_REG), name='dense_1'),
    Dropout(DROPOUT_RATE * 0.5, name='dropout_3'),

    # 6. Output: probability of being phishing (0 → 1)
    Dense(1, activation='sigmoid', name='output')

], name='BiLSTM_Phishing_Detector')

model.compile(
    optimizer = tf.keras.optimizers.Adam(learning_rate=1e-3),
    loss      = 'binary_crossentropy',
    metrics   = [
        'accuracy',
        tf.keras.metrics.Precision(name='precision'),
        tf.keras.metrics.Recall(name='recall'),
        tf.keras.metrics.AUC(name='auc')
    ]
)
model.summary()
print()

# ── 8. Class Weights ──────────────────────────────────────────────────────────
cw_arr = compute_class_weight('balanced', classes=np.unique(y_train), y=y_train)
class_weights = {0: float(cw_arr[0]), 1: float(cw_arr[1])}
print(f"⚖️  Class weights: {class_weights}")
print()

# ── 9. Callbacks ──────────────────────────────────────────────────────────────
# Use the .keras format (recommended for TF ≥ 2.12, avoids .h5 warnings)
MODEL_PATH = os.path.join(MODEL_DIR, 'bilstm_phishing_best.keras')

callbacks = [
    EarlyStopping(
        monitor='val_loss', patience=3,
        restore_best_weights=True, verbose=1
    ),
    ModelCheckpoint(
        MODEL_PATH, monitor='val_loss',
        save_best_only=True, verbose=1
    ),
    ReduceLROnPlateau(
        monitor='val_loss', factor=0.5,
        patience=2, min_lr=1e-6, verbose=1
    )
]

# ── 10. Train ─────────────────────────────────────────────────────────────────
print("🚀 Training started...\n")
history = model.fit(
    X_train_pad, y_train,
    validation_data = (X_val_pad, y_val),
    epochs          = 4,
    batch_size      = BATCH_SIZE,
    class_weight    = class_weights,
    callbacks       = callbacks,
    verbose         = 1
)
print("\n✅ Training complete!")
print()

# ── 11. Training Curves ───────────────────────────────────────────────────────
print("📊 Plotting training curves...")
hist = history.history
ep   = range(1, len(hist['loss']) + 1)

fig, axes = plt.subplots(1, 3, figsize=(18, 5))

for ax, (train_key, val_key), title in zip(
    axes,
    [('loss', 'val_loss'), ('accuracy', 'val_accuracy'), ('auc', 'val_auc')],
    ['Loss', 'Accuracy', 'AUC']
):
    ax.plot(ep, hist[train_key], 'b-o', markersize=4, label='Train')
    ax.plot(ep, hist[val_key],   'r-o', markersize=4, label='Validation')
    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.set_xlabel('Epoch')
    ax.set_ylabel(title)
    ax.legend()
    ax.grid(True, alpha=0.3)

plt.suptitle('BiLSTM Training Curves', fontsize=15, fontweight='bold')
plt.tight_layout()
curves_path = os.path.join(MODEL_DIR, 'training_curves.png')
plt.savefig(curves_path, dpi=150, bbox_inches='tight')
plt.close()
print(f"   ✅ Saved → {curves_path}")
print("   💡 Open the file in VSCode to view the plot.")

# Overfitting check
gap = hist['accuracy'][-1] - hist['val_accuracy'][-1]
print(f"\n📊 Overfitting Check:")
print(f"   Train Acc : {hist['accuracy'][-1]:.4f}")
print(f"   Val   Acc : {hist['val_accuracy'][-1]:.4f}")
print(f"   Gap       : {gap:.4f}", end=' ')
print("⚠️  Possible overfitting! Consider increasing DROPOUT_RATE." if gap > 0.05
      else "✅ Good generalization!")

# ── 12. Save Config ───────────────────────────────────────────────────────────
config = {
    'MAX_LEN':    MAX_LEN,
    'VOCAB_SIZE': VOCAB_SIZE,
    'EMBED_DIM':  EMBED_DIM,
    'THRESHOLD':  THRESHOLD,
    'model_file': 'bilstm_phishing_best.keras'   # so Part B knows what to load
}
with open(os.path.join(MODEL_DIR, 'config.json'), 'w') as f:
    json.dump(config, f, indent=2)

print("\n" + "=" * 55)
print("✅ PART A COMPLETE")
print("=" * 55)
print(f"   Model     → {MODEL_PATH}")
print(f"   Tokenizer → {MODEL_DIR}/tokenizer.pkl")
print(f"   Config    → {MODEL_DIR}/config.json")
print(f"   Test data → {MODEL_DIR}/X_test_pad.npy  /  y_test.npy")
print(f"   Plots     → {MODEL_DIR}/training_curves.png")
print("=" * 55)
print("\n▶️  Now run:  python partB_detect.py")