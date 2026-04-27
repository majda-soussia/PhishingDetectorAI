# 🛡️ Phishing Email Detection using Deep Learning (BiLSTM)

## 📌 Project Overview

Phishing attacks are one of the most common cybersecurity threats, targeting both individuals and organizations through fraudulent emails. These emails attempt to steal sensitive information such as login credentials, financial data, or personal information.

This project aims to build an intelligent system capable of automatically detecting phishing emails using Natural Language Processing (NLP) and Deep Learning techniques.

---

## 🎯 Objectives

* Detect phishing (malicious) emails automatically
* Build a robust NLP-based classification model
* Evaluate the model using standard performance metrics
* Reduce the risk of cyber-attacks through early detection

---

## 📊 Dataset

The dataset used in this project consists of labeled emails:

* **Phishing (1)** → malicious emails
* **Legitimate (0)** → normal emails

### Dataset characteristics:

* ~76,000 emails
* Balanced distribution (~53% phishing, ~47% legitimate)
* Features include:

  * Subject
  * Body
  * Combined text
  * Label

---

## 🔄 Data Preprocessing

The following preprocessing steps were applied:

* Text cleaning (lowercasing, removing punctuation and special characters)
* Removing empty or invalid entries
* Tokenization (converting text into sequences of integers)
* Padding sequences to a fixed length (300 tokens)

The dataset is split as follows:

* 70% Training set
* 15% Validation set
* 15% Test set

---

## 🧠 Model Architecture (BiLSTM)

A Bidirectional Long Short-Term Memory (BiLSTM) model is used to capture contextual information from email text.

### Architecture:

* Embedding Layer
* Bidirectional LSTM Layer (x2)
* Dropout Layers (to prevent overfitting)
* Global Max Pooling
* Dense Layer
* Output Layer (Sigmoid activation)

### Why BiLSTM?

* Captures context from both past and future words
* Suitable for sequential text data
* Improves understanding of phishing patterns

---

## ⚙️ Technologies Used

* Python
* TensorFlow / Keras
* Scikit-learn
* Pandas, NumPy
* Matplotlib, Seaborn
* NLTK

---

## 🚀 Training

The model is trained on the labeled dataset using supervised learning.

### Key parameters:

* Epochs: 20
* Batch size: configurable
* Loss function: Binary Crossentropy
* Optimizer: Adam

---

## 📈 Evaluation Metrics

The model is evaluated using:

* **Accuracy** → overall correctness
* **Precision** → correctness of phishing detection
* **Recall** → ability to detect phishing emails
* **F1-score** → balance between precision and recall
* **AUC** → overall model performance

---

## 📊 Results

The model achieves strong performance:

* Accuracy: ~85%+
* AUC: ~0.90+

These results demonstrate the effectiveness of deep learning in detecting phishing emails.

---

## 📉 Training Visualization

Training curves (Loss, Accuracy, AUC) are generated and saved as:

```
training_curves.png
```

These plots help analyze:

* Model convergence
* Overfitting or underfitting

---

## 📁 Project Structure

```
project/
│
├── model/
│   ├── data/
│   ├── models/
│   │   ├── bilstm_phishing_best.keras
│   │   ├── tokenizer.pkl
│   │   ├── config.json
│   │   └── training_curves.png
│   ├── training.py
│   └── partB_detect.py
│
├── README.md
```

---

## ▶️ How to Run

### 1. Install dependencies

```
pip install tensorflow scikit-learn nltk tqdm matplotlib seaborn pandas numpy
```

### 2. Train the model

```
python model/training.py
```

### 3. Run detection (Part B)

```
python model/partB_detect.py
```

---

## 🧪 Future Improvements

* Use Transformer models (e.g., BERT)
* Add real-time email filtering
* Improve preprocessing with advanced NLP techniques
* Deploy as a web application

---

## 🛡️ Conclusion

This project demonstrates how deep learning, specifically BiLSTM models, can effectively detect phishing emails. It highlights the importance of AI in enhancing cybersecurity systems and protecting users from malicious attacks.

---

## 👩‍💻 Author

* Majda Soussia

---

