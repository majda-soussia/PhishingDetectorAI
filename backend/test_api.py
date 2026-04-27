# =============================================================================
#  🧪  test_api.py — Test the Flask API with real email examples
#  Run AFTER starting the backend:  python app.py
#  Then in another terminal:        python test_api.py
# =============================================================================

import requests
import json

API = "http://localhost:5000"

# ── Test emails ───────────────────────────────────────────────────────────────
TESTS = [
    # ── PHISHING EMAILS ───────────────────────────────────────────────────────
    {
        "type": "PHISHING",
        "subject": "URGENT: Your account will be suspended in 24h!",
        "body": (
            "Dear Customer, we detected suspicious activity on your account. "
            "Click the link IMMEDIATELY to verify your identity and avoid suspension: "
            "http://secure-login-update.xyz/verify?token=abc123free "
            "Failure to act will result in permanent account termination. "
            "The Security Team"
        )
    },
    {
        "type": "PHISHING",
        "subject": "CONGRATULATIONS! You WON $1,000,000 — Claim NOW",
        "body": (
            "You have been selected as our lucky winner! "
            "Claim your FREE prize of ONE MILLION DOLLARS immediately. "
            "Send your full name, address, and bank account number to claim. "
            "This offer expires in 48 hours. Act NOW! "
            "http://prize-claim-winner.info/get-money"
        )
    },
    {
        "type": "PHISHING",
        "subject": "CONFIDENTIAL: $15.5 Million Business Proposal",
        "body": (
            "Dear Friend, I am DR. JAMES KOFI, senior official at the Central Bank of Nigeria. "
            "I have a business proposal of $15.5 million USD that requires your assistance. "
            "This transaction is 100% risk free and legal. "
            "Reply with your bank details and full name to proceed. "
            "You will receive 40% of the total amount."
        )
    },
    {
        "type": "PHISHING",
        "subject": "Your PayPal account has been limited",
        "body": (
            "Your PayPal account access has been limited. "
            "To restore your account, please verify your information immediately at: "
            "http://paypal-secure-verify.support/restore?id=99182 "
            "If you do not verify within 12 hours your account will be permanently closed. "
            "PayPal Security Team"
        )
    },
    {
        "type": "PHISHING",
        "subject": "Your package could not be delivered — action required",
        "body": (
            "We attempted to deliver your package but no one was available. "
            "Please reschedule your delivery urgently at: "
            "http://track-parcel-now.info/redeliver?id=88347 "
            "Your package will be returned to sender after 48 hours if no action is taken."
        )
    },

    # ── LEGITIMATE EMAILS ─────────────────────────────────────────────────────
    {
        "type": "LEGITIMATE",
        "subject": "Meeting notes from yesterday's product review",
        "body": (
            "Hi team, please find below the notes from yesterday's product review meeting. "
            "Key decisions: we will proceed with the Q3 roadmap as discussed. "
            "Action items have been assigned to respective team leads. "
            "Next meeting is scheduled for Thursday at 3pm in room B. "
            "Best regards, Sarah"
        )
    },
    {
        "type": "LEGITIMATE",
        "subject": "Your order has been shipped — Order #48291",
        "body": (
            "Hello, your order #48291 has been shipped and is on its way! "
            "Estimated delivery: 3-5 business days. "
            "You can track your package at: https://www.amazon.com/orders/48291 "
            "Thank you for shopping with us. "
            "Amazon Customer Service"
        )
    },
    {
        "type": "LEGITIMATE",
        "subject": "Invitation: Team lunch this Friday at 12:30",
        "body": (
            "Hi everyone, "
            "We are organizing a team lunch this Friday at 12:30pm at La Piazza restaurant. "
            "Please let me know by Wednesday if you can attend so I can make the reservation. "
            "Looking forward to seeing everyone! "
            "Cheers, Marc"
        )
    },
    {
        "type": "LEGITIMATE",
        "subject": "Q3 Financial Report — Draft for review",
        "body": (
            "Dear all, please find attached the draft Q3 financial report for your review. "
            "Key highlights: revenue up 12% YoY, operating costs reduced by 8%. "
            "Please send your feedback by end of day Friday. "
            "The full presentation will be ready for the board meeting next Monday. "
            "Best, Finance Team"
        )
    },
    {
        "type": "LEGITIMATE",
        "subject": "Your GitHub pull request was merged",
        "body": (
            "Hi developer, your pull request #347 'Fix authentication bug in login flow' "
            "has been successfully merged into main by @reviewer. "
            "The changes will be deployed to production in the next release cycle. "
            "Thank you for your contribution! "
            "GitHub Notifications"
        )
    },
]

# ── Run Tests ─────────────────────────────────────────────────────────────────
def run_tests():
    print("\n" + "="*65)
    print("🧪  PHISHING DETECTOR API TEST")
    print("="*65)

    # Health check first
    try:
        r = requests.get(f"{API}/health", timeout=5)
        print(f"✅ API Health: {r.json()['message']}\n")
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        print("   Make sure Flask is running:  python app.py")
        return

    correct = 0
    total   = len(TESTS)

    for i, test in enumerate(TESTS, 1):
        try:
            r = requests.post(
                f"{API}/predict",
                json={"subject": test["subject"], "body": test["body"]},
                timeout=30
            )
            result = r.json()

            expected = test["type"]
            got      = result.get("verdict", "ERROR")
            prob     = result.get("phishing_prob", 0)
            conf     = result.get("confidence", 0)
            ms       = result.get("elapsed_ms", "?")
            correct_flag = "✅" if got == expected else "❌"

            if got == expected:
                correct += 1

            print(f"{correct_flag} Test {i:02d} | Expected: {expected:10s} | Got: {got:10s} | "
                  f"Prob: {prob*100:5.1f}% | Conf: {conf*100:5.1f}% | {ms}ms")
            print(f"         Subject: {test['subject'][:60]}")
            print()

        except Exception as e:
            print(f"❌ Test {i:02d} ERROR: {e}\n")

    print("="*65)
    accuracy = correct / total * 100
    print(f"📊 Results: {correct}/{total} correct ({accuracy:.0f}% accuracy)")
    if accuracy == 100:
        print("🎉 Perfect score! All emails correctly classified.")
    elif accuracy >= 80:
        print("✅ Good performance!")
    else:
        print("⚠️  Some misclassifications — check threshold in config.json")
    print("="*65 + "\n")


if __name__ == '__main__':
    run_tests()