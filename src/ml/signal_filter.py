import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import joblib
import logging

logger = logging.getLogger(__name__)

class SignalFilter:
    def __init__(self, model_path=None):
        self.model = LogisticRegression()
        self.scaler = StandardScaler()
        self.trained = False
        if model_path and model_path.exists():
            self.load(model_path)

    def train(self, trade_features: pd.DataFrame, labels: pd.Series):
        """trade_features: DataFrame of features, labels: 1=win, 0=loss."""
        if len(trade_features) < 20:
            logger.warning("Not enough trades to train ML filter")
            return
        X = self.scaler.fit_transform(trade_features)
        self.model.fit(X, labels)
        self.trained = True

    def predict_proba(self, features: dict) -> float:
        """Return probability of win for a new signal."""
        if not self.trained:
            return 0.5
        X = pd.DataFrame([features])
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)[0][1]

    def save(self, path):
        joblib.dump({'model': self.model, 'scaler': self.scaler}, path)

    def load(self, path):
        data = joblib.load(path)
        self.model = data['model']
        self.scaler = data['scaler']
        self.trained = True