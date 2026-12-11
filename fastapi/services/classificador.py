from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
from config import MODELS_DIR

from models.predict import Intent

@dataclass(frozen=True)
class LoadedClassifier:
    pipeline: Any
    model_name: str

def load_classifier(model_name):
    path = MODELS_DIR / f"{model_name}.joblib"
    pipeline = joblib.load(path)

    return LoadedClassifier(pipeline=pipeline, model_name=model_name)


def predict_intent(classifier:LoadedClassifier , text:str) -> tuple[Intent, float, str]:

    label = str(classifier.pipeline.predict([text])[0])
    intent = Intent(label)

    probabilities = classifier.pipeline.predict_proba([text])[0]
    classes = list(classifier.pipeline.classes_)

    class_idx = classes.index(label)
    probability = float(probabilities[class_idx])

    probability = max(0.0, min(1.0, round(probability, 4)))
    return intent, probability, classifier.model_name