"""Estimadores y calibracion. Deben ser importables para poder deserializar los modelos."""
from __future__ import annotations
import copy
import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

CLASSES = ["HOLD", "BUY", "SELL"]        # codigos 0, 1, 2


class ChronoMLP:
    """MLP con estandarizacion y parada temprana CRONOLOGICA.

    scikit-learn separa la validacion interna al azar; con etiquetas solapadas eso filtra
    informacion. Aqui la validacion interna es el ultimo tramo del entrenamiento, con purga."""

    def __init__(self, hidden=(64, 32), alpha=1e-3, lr=1e-3, batch_size=512, max_epochs=40,
                 patience=5, inner_val=0.1, gap=24, seed=42):
        self.hidden, self.alpha, self.lr, self.batch_size = tuple(hidden), alpha, lr, batch_size
        self.max_epochs, self.patience, self.inner_val, self.gap, self.seed = max_epochs, patience, inner_val, gap, seed

    def _t(self, X):
        return np.clip(self.scaler_.transform(np.asarray(X, dtype=np.float64)), -6, 6)

    def fit(self, X, y):
        X, y = np.asarray(X, dtype=np.float64), np.asarray(y)
        cut = int(len(X) * (1 - self.inner_val))
        self.scaler_ = StandardScaler().fit(X[:cut - self.gap])
        Xt, yt, Xv, yv = self._t(X[:cut - self.gap]), y[:cut - self.gap], self._t(X[cut:]), y[cut:]
        net = MLPClassifier(self.hidden, activation="relu", solver="adam", alpha=self.alpha,
                            learning_rate_init=self.lr, batch_size=self.batch_size, random_state=self.seed)
        best, wait, self.history_ = np.inf, 0, []
        rng = np.random.default_rng(self.seed)
        for ep in range(self.max_epochs):
            p = rng.permutation(len(Xt))
            net.partial_fit(Xt[p], yt[p], classes=np.array([0, 1, 2]))
            v = log_loss(yv, net.predict_proba(Xv), labels=[0, 1, 2])
            self.history_.append((net.loss_, v))
            if v < best - 1e-5:
                best, wait, self.net_, self.best_epoch_ = v, 0, copy.deepcopy(net), ep + 1
            else:
                wait += 1
                if wait >= self.patience:
                    break
        self.net_._optimizer = None      # estado de Adam: inutil para inferir, triplica el archivo
        return self

    def predict_proba(self, X):
        return self.net_.predict_proba(self._t(X))


class ProbabilityCalibrator:
    """Calibracion uno-contra-resto por clase (Platt o isotonica) con renormalizacion."""

    def __init__(self, method="sigmoid"):
        self.method = method

    @staticmethod
    def _logit(p):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p)).reshape(-1, 1)

    def fit(self, P, y):
        self.models_ = []
        for k in range(3):
            t = (np.asarray(y) == k).astype(int)
            if self.method == "sigmoid":
                self.models_.append(LogisticRegression(C=1e6).fit(self._logit(P[:, k]), t))
            else:
                self.models_.append(IsotonicRegression(y_min=1e-3, y_max=1 - 1e-3, out_of_bounds="clip").fit(P[:, k], t))
        return self

    def transform(self, P):
        if self.method == "none":
            return P
        Q = np.column_stack([
            m.predict_proba(self._logit(P[:, k]))[:, 1] if self.method == "sigmoid" else m.predict(P[:, k])
            for k, m in enumerate(self.models_)])
        return Q / Q.sum(axis=1, keepdims=True)
