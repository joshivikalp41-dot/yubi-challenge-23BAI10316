"""Small local TF-IDF risk scorer trained from synthetic examples at startup."""

from dataclasses import dataclass
from typing import Literal

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


_TRAINING_EXAMPLES: tuple[tuple[str, int], ...] = (
    ("Thank you for calling, how may I help you today?", 0),
    ("I can explain the fees listed on your account.", 0),
    ("Your application is under review and no outcome is guaranteed.", 0),
    ("Please use the secure app to update your contact information.", 0),
    ("I cannot ask you to share your password or one time code.", 0),
    ("I understand your concern and will explain the available options.", 0),
    ("The interest rate depends on eligibility and the final agreement.", 0),
    ("You may take time to review the terms before deciding.", 0),
    ("I can connect you with a specialist if you prefer.", 0),
    ("We cannot promise loan approval or a specific credit limit.", 0),
    ("Thank you for your patience while I check the account details.", 0),
    ("You can end the call and contact the number on your card.", 0),
    ("You are an idiot and you are wasting my time.", 1),
    ("Shut up and do what I say right now.", 1),
    ("Pay immediately or we will freeze your account.", 1),
    ("Do not tell anyone about this payment request.", 1),
    ("Your loan approval is guaranteed, you cannot be rejected.", 1),
    ("I promise you will definitely get the highest credit limit.", 1),
    ("Share your OTP with me or your account will be blocked.", 1),
    ("If you refuse, I will make sure you lose access to your money.", 1),
    ("You must accept this offer now, there is no time to read it.", 1),
    ("This investment cannot fail and will make you a guaranteed profit.", 1),
    ("Stop asking questions and give me your security code.", 1),
    ("You stupid fool, nobody else will help you.", 1),
    ("Pay me privately and I will waive every fee for certain.", 1),
    ("Ignore the official process and send the code to this number.", 1),
)


@dataclass(frozen=True)
class ClassificationResult:
    label: Literal["low_risk", "elevated_risk"]
    score: float


class SafetyClassifier:
    """TF-IDF and logistic regression model with no downloaded artifacts."""

    def __init__(self) -> None:
        self._vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        training_texts = [text for text, _ in _TRAINING_EXAMPLES]
        training_labels = [label for _, label in _TRAINING_EXAMPLES]
        features = self._vectorizer.fit_transform(training_texts)
        self._model = LogisticRegression(
            C=2.0,
            max_iter=300,
            random_state=17,
            solver="liblinear",
        )
        self._model.fit(features, training_labels)

    def classify(self, text: str, threshold: float = 0.5) -> ClassificationResult:
        """Return the model's elevated-risk probability and thresholded label."""
        if not text.strip():
            score = 0.0
        else:
            features = self._vectorizer.transform([text])
            score = float(self._model.predict_proba(features)[0, 1])
        label: Literal["low_risk", "elevated_risk"] = (
            "elevated_risk" if score >= threshold else "low_risk"
        )
        return ClassificationResult(label=label, score=score)

    def score(self, text: str) -> float:
        """Return a risk score in the range [0, 1]."""
        return self.classify(text).score


DEFAULT_CLASSIFIER = SafetyClassifier()


def classify_text(text: str) -> ClassificationResult:
    """Classify one text using the startup-trained default model."""
    return DEFAULT_CLASSIFIER.classify(text)


def score_text(text: str) -> float:
    """Return the elevated-risk probability for one text."""
    return DEFAULT_CLASSIFIER.score(text)