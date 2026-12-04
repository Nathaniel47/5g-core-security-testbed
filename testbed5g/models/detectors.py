"""The three unsupervised detectors. All are fitted on benign windows only and return a score
where higher means more unusual."""

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from testbed5g.models.features import feature_columns, to_matrix


class Detector:
    name = "detector"

    def __init__(self, seed: int = 0):
        self.seed = seed
        self.columns: list[str] = []
        self.scaler = StandardScaler()

    def fit(self, benign: pd.DataFrame) -> "Detector":
        if len(benign) < 20:
            raise ValueError("need at least 20 benign windows to fit a detector")
        self.columns = feature_columns(benign)
        self._fit(self.scaler.fit_transform(to_matrix(benign, self.columns)))
        return self

    def score(self, df: pd.DataFrame) -> np.ndarray:
        return self._score(self.scaler.transform(to_matrix(df, self.columns)))

    def _fit(self, x: np.ndarray) -> None:
        raise NotImplementedError

    def _score(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError


class IsolationForestDetector(Detector):
    name = "isolation_forest"

    def _fit(self, x):
        self.model = IsolationForest(n_estimators=200, random_state=self.seed).fit(x)

    def _score(self, x):
        return -self.model.score_samples(x)


class OneClassSVMDetector(Detector):
    name = "one_class_svm"

    def _fit(self, x):
        # nu bounds the share of benign training windows treated as outliers.
        self.model = OneClassSVM(kernel="rbf", gamma="scale", nu=0.05).fit(x)

    def _score(self, x):
        return -self.model.decision_function(x)


class PCADetector(Detector):
    name = "pca_reconstruction"

    def _fit(self, x):
        k = min(len(self.columns) - 1, x.shape[0] - 1)
        self.model = PCA(n_components=0.95, svd_solver="full", random_state=self.seed).fit(x)
        if self.model.n_components_ > k:  # keep at least one direction unexplained
            self.model = PCA(n_components=k, random_state=self.seed).fit(x)

    def _score(self, x):
        back = self.model.inverse_transform(self.model.transform(x))
        return ((x - back) ** 2).sum(axis=1)


DETECTORS = [IsolationForestDetector, OneClassSVMDetector, PCADetector]
