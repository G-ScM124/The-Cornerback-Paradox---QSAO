"""Grouped cross-fitting with disjoint defender AND game training support.

The Cartesian folds exclude every held-out CB and every held-out game. Shared
play records stay together. Category levels, numeric medians/scales and fits use
training observations only. This is retrospective cross-fitting, not forecasting.
"""

from dataclasses import dataclass
import hashlib

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.optimize import minimize
from scipy.special import expit

from study_config import CONTEXT_PENALTY, IDENTITY_PENALTY, FOLDS


def stable_fold(value, folds=FOLDS, namespace=""):
    return int.from_bytes(hashlib.sha256(f"{namespace}:{value}".encode()).digest()[:8], "big") % folds


def fold_columns(rows, folds=FOLDS):
    return (rows.cb_id.map(lambda x: stable_fold(x, folds, "cb")).to_numpy(),
            rows.gameId.map(lambda x: stable_fold(x, folds, "game")).to_numpy())


@dataclass
class Design:
    numeric: tuple
    categorical: tuple
    medians: np.ndarray
    scales: np.ndarray
    levels: dict
    names: list
    penalties: np.ndarray

    @classmethod
    def fit(cls, rows, numeric=(), categorical=(), weights=None):
        numeric, categorical = tuple(numeric), tuple(categorical)
        # Medians are training-only. Positive bootstrap weights preserve support;
        # fixed preprocessing within a refit is explicit, not outcome-dependent.
        raw = rows[list(numeric)].apply(pd.to_numeric, errors="raise").to_numpy(float)
        medians = np.array([np.median(v[np.isfinite(v)]) if np.isfinite(v).any() else 0
                            for v in raw.T])
        filled = np.where(np.isfinite(raw), raw, medians)
        scales = np.std(filled, axis=0)
        scales = np.where(scales > 1e-8, scales, 1)
        levels = {c: sorted(rows[c].astype("string").fillna("<MISSING>").unique()) for c in categorical}
        names = ["Intercept"] + list(numeric) + [f"{c}:missing" for c in numeric]
        for c in categorical:
            names.extend(f"{c}={v}" for v in levels[c])
        penalties = np.full(len(names), CONTEXT_PENALTY, dtype=float)
        penalties[0] = 0
        for i, name in enumerate(names):
            if name.split("=")[0] in {"passer_gsis_id", "target_id", "assigned_receiver_id"}:
                penalties[i] = IDENTITY_PENALTY
        return cls(numeric, categorical, medians, scales, levels, names, penalties)

    def transform(self, rows):
        raw = rows[list(self.numeric)].apply(pd.to_numeric, errors="raise").to_numpy(float)
        missing = ~np.isfinite(raw)
        filled = np.where(missing, self.medians, raw)
        blocks = [sparse.csr_matrix(np.column_stack([
            np.ones(len(rows)), (filled - self.medians) / self.scales, missing.astype(float)]))]
        unseen = {}
        for c in self.categorical:
            values = rows[c].astype("string").fillna("<MISSING>")
            codes = pd.Index(self.levels[c]).get_indexer(values)
            known = codes >= 0
            blocks.append(sparse.csr_matrix((np.ones(known.sum()),
                (np.flatnonzero(known), codes[known])), shape=(len(rows), len(self.levels[c]))))
            unseen[c] = int((~known).sum())
        return sparse.hstack(blocks, format="csr"), unseen


def fit_coefficients(x, y, weights, penalties, family="binary", start=None):
    y, weights = np.asarray(y, float), np.asarray(weights, float)
    if not np.isfinite(y).all() or not np.isfinite(weights).all() or (weights <= 0).any():
        raise ValueError("Need finite outcomes and positive training weights")
    if family == "binary" and not np.isin(y, [0, 1]).all():
        raise ValueError("Binary family requires 0/1 outcomes")
    if family not in {"binary", "gaussian"}:
        raise ValueError("Unknown family")
    if family == "gaussian":
        gram = x.T @ x.multiply(weights[:, None]) + sparse.diags(penalties)
        beta = spsolve(gram.tocsc(), np.asarray(x.T @ (weights*y)).ravel())
        residual = np.asarray(x @ beta).ravel()-y
        gradient = np.asarray(x.T @ (weights*residual)).ravel()+penalties*beta
        if not np.isfinite(beta).all() or np.abs(gradient).max() > 1e-5:
            raise RuntimeError("Penalized Gaussian solve failed")
        return beta, {"iterations": 1, "objective": float(.5*np.dot(weights, residual**2)+.5*np.dot(penalties, beta**2)),
                      "maximum_gradient": float(np.abs(gradient).max()), "converged": True}
    mean = np.average(y, weights=weights)
    initial = np.zeros(x.shape[1])
    initial[0] = np.log(np.clip(mean, 1e-6, 1-1e-6) / np.clip(1-mean, 1e-6, 1)) if family == "binary" else mean
    if start is not None:
        initial = np.asarray(start, float).copy()

    def objective(beta):
        eta = np.asarray(x @ beta).ravel()
        if family == "binary":
            loss = np.dot(weights, np.logaddexp(0, eta) - y * eta)
            residual = expit(eta) - y
        else:
            residual = eta - y
            loss = .5 * np.dot(weights, residual ** 2)
        gradient = np.asarray(x.T @ (weights * residual)).ravel() + penalties * beta
        return loss + .5 * np.dot(penalties, beta ** 2), gradient

    result = minimize(objective, initial, jac=True, method="L-BFGS-B",
                      options={"maxiter": 1000, "maxls": 80, "ftol": 1e-11, "gtol": 1e-6})
    if not result.success:
        # Same convex objective, fresh optimizer start; never drop failed draws
        # or change the penalty to make a fit converge.
        initial = np.zeros(x.shape[1])
        initial[0] = np.log(np.clip(mean, 1e-6, 1-1e-6)/np.clip(1-mean, 1e-6, 1))
        result = minimize(objective, initial, jac=True, method="L-BFGS-B",
                          options={"maxiter": 2000, "maxls": 100, "ftol": 1e-10, "gtol": 1e-6})
    if not result.success or not np.isfinite(result.x).all():
        raise RuntimeError(f"Model did not converge: {result.message}")
    return result.x, {"iterations": int(result.nit), "objective": float(result.fun),
                      "maximum_gradient": float(np.abs(result.jac).max()),
                      "converged": bool(result.success)}


class CrossFit:
    def __init__(self, rows, outcome, numeric=(), categorical=(), family="binary", folds=FOLDS):
        self.rows = rows.reset_index(drop=True).copy()
        self.y = self.rows[outcome].to_numpy(float)
        self.family = family
        self.fits = []
        self.last_coefficients = []
        self.fold_a, self.fold_b = fold_columns(self.rows, folds)
        if self.rows.duplicated(["gameId", "playId", "cb_id"]).any():
            raise ValueError("Duplicate defender-play model rows")
        for a in range(folds):
            for b in range(folds):
                test = (self.fold_a == a) & (self.fold_b == b)
                if not test.any():
                    continue
                train = (self.fold_a != a) & (self.fold_b != b)
                if train.sum() < 10:
                    raise ValueError("Insufficient disjoint CB/game training support")
                design = Design.fit(self.rows.loc[train], numeric, categorical)
                x_train, _ = design.transform(self.rows.loc[train])
                x_test, unseen = design.transform(self.rows.loc[test])
                self.fits.append((train, test, design, x_train, x_test, unseen, a, b))
                self.last_coefficients.append(None)

    def predict(self, row_weights=None, retain_coefficients=False):
        weights = np.ones(len(self.rows)) if row_weights is None else np.asarray(row_weights, float)
        if weights.shape != (len(self.rows),) or not np.isfinite(weights).all() or (weights <= 0).any():
            raise ValueError("Need aligned positive row weights")
        predicted = np.full(len(self.rows), np.nan)
        diagnostics, coefficients = [], []
        for i, (train, test, design, x_train, x_test, unseen, a, b) in enumerate(self.fits):
            beta, fit = fit_coefficients(x_train, self.y[train], weights[train], design.penalties,
                                         self.family, self.last_coefficients[i])
            # Warm starts change computation only, not objective or stopping policy.
            self.last_coefficients[i] = beta
            eta = np.asarray(x_test @ beta).ravel()
            predicted[test] = expit(eta) if self.family == "binary" else eta
            diagnostics.append({"cb_fold": a, "game_fold": b, "training_rows": int(train.sum()),
                "training_events_or_sum": float(self.y[train].sum()), "evaluation_rows": int(test.sum()),
                "design_columns": len(beta), "unseen_category_rows": unseen, **fit})
            if retain_coefficients:
                coefficients.extend({"cb_fold": a, "game_fold": b, "feature": n, "coefficient": float(v)}
                                    for n, v in zip(design.names, beta))
        if not np.isfinite(predicted).all():
            raise ValueError("Missing cross-fitted prediction")
        return predicted, diagnostics, coefficients


class ForwardFit(CrossFit):
    """Freeze weeks 1–4 fits, exclude focal CB group, evaluate weeks 5–9.

    Later outcomes/context never fit preprocessing or coefficients. All later
    rows receive predictions; the cohort filter is applied only for summaries.
    """
    def __init__(self, rows, outcome, numeric=(), categorical=(), family="binary", folds=FOLDS):
        self.rows = rows.reset_index(drop=True).copy()
        self.y = self.rows[outcome].to_numpy(float)
        self.family = family
        self.fits, self.last_coefficients = [], []
        self.fold_a, self.fold_b = fold_columns(self.rows, folds)
        self.evaluation_mask = self.rows.week.ge(5).to_numpy()
        if self.rows.duplicated(["gameId", "playId", "cb_id"]).any():
            raise ValueError("Duplicate defender-play model rows")
        if set(self.rows.loc[self.rows.week.le(4), "gameId"]) & set(self.rows.loc[self.rows.week.ge(5), "gameId"]):
            raise ValueError("Temporal games overlap")
        for a in range(folds):
            test = (self.fold_a == a) & self.evaluation_mask
            if not test.any():
                continue
            train = (self.fold_a != a) & self.rows.week.le(4).to_numpy()
            if train.sum() < 10:
                raise ValueError("Insufficient early training support")
            design = Design.fit(self.rows.loc[train], numeric, categorical)
            x_train, _ = design.transform(self.rows.loc[train])
            x_test, unseen = design.transform(self.rows.loc[test])
            self.fits.append((train, test, design, x_train, x_test, unseen, a, -1))
            self.last_coefficients.append(None)

    def predict(self, row_weights=None, retain_coefficients=False):
        # Parent checks completeness; early rows are outside this prediction task.
        predicted, diagnostics, coefficients = self._predict_forward(row_weights, retain_coefficients)
        return predicted, diagnostics, coefficients

    def _predict_forward(self, row_weights, retain_coefficients):
        weights = np.ones(len(self.rows)) if row_weights is None else np.asarray(row_weights, float)
        if weights.shape != (len(self.rows),) or not np.isfinite(weights).all() or (weights <= 0).any():
            raise ValueError("Need aligned positive row weights")
        predicted = np.full(len(self.rows), np.nan)
        diagnostics, coefficients = [], []
        for i, (train, test, design, x_train, x_test, unseen, a, b) in enumerate(self.fits):
            beta, fit = fit_coefficients(x_train, self.y[train], weights[train], design.penalties,
                                         self.family, self.last_coefficients[i])
            self.last_coefficients[i] = beta
            eta = np.asarray(x_test @ beta).ravel()
            predicted[test] = expit(eta) if self.family == "binary" else eta
            diagnostics.append({"cb_fold": a, "game_fold": b, "training_rows": int(train.sum()),
                "training_events_or_sum": float(self.y[train].sum()), "evaluation_rows": int(test.sum()),
                "design_columns": len(beta), "unseen_category_rows": unseen, **fit})
            if retain_coefficients:
                coefficients.extend({"cb_fold": a, "game_fold": b, "feature": n, "coefficient": float(v)}
                                    for n, v in zip(design.names, beta))
        if not np.isfinite(predicted[self.evaluation_mask]).all() or np.isfinite(predicted[~self.evaluation_mask]).any():
            raise ValueError("Forward predictions violate temporal evaluation scope")
        return predicted, diagnostics, coefficients


def binary_metrics(y, p, weights):
    y, p, w = np.asarray(y, float), np.asarray(p, float), np.asarray(weights, float)
    if not np.isin(y, [0, 1]).all() or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Invalid binary outcome/prediction")
    p = np.clip(p, 1e-12, 1-1e-12)
    return {"log_loss": float(np.average(-y*np.log(p)-(1-y)*np.log1p(-p), weights=w)),
            "brier_score": float(np.average((y-p)**2, weights=w)),
            "observed": float(np.dot(w, y)), "expected": float(np.dot(w, p)),
            "weight": float(w.sum())}
