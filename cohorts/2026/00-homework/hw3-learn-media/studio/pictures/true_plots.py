"""The colors, the first seven plots and small helpers that all pictures share.

An image model cannot draw a correct diagram. So scikit-learn computes every line here from real
measurements that come with scikit-learn, and Matplotlib draws it.

Notes
-----
For developers: each function draws on the given axes and returns the numbers that prove the plot.
The tests check these numbers. The code is our own. The examples were the model for the idea.

See Also
--------
topic_plots.py : More plots of the same kind.

References
----------
Examples: https://scikit-learn.org/stable/auto_examples/index.html
Data sets: https://scikit-learn.org/stable/datasets/toy_dataset.html
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

BLUE, ORANGE, GREEN, GREY = "#0072b2", "#d55e00", "#009e73", "#8a8f98"  # readable if color-blind
LIGHT = ("#cfe4f2", "#f8dcc8", "#cdeadf")
SITE = "https://scikit-learn.org/stable/"

DIABETES_NAMES = {
    "age": "age", "sex": "sex", "bmi": "body mass index", "bp": "blood pressure",
    "s1": "cholesterol", "s2": "LDL", "s3": "HDL", "s4": "cholesterol / HDL",
    "s5": "triglycerides (log)", "s6": "blood sugar",
}  # fmt: skip

type Facts = dict[str, Any]


def _diabetes(*columns: str) -> tuple[np.ndarray, np.ndarray]:
    """Columns of the diabetes study in real units, and how far the disease went a year later."""
    from sklearn.datasets import load_diabetes

    data = load_diabetes(scaled=False)
    wanted = list(columns) or data.feature_names
    return data.data[:, [data.feature_names.index(c) for c in wanted]], data.target


def _standard(x: np.ndarray) -> np.ndarray:
    return (x - x.mean(0)) / x.std(0)


def _points(ax: Any, x: np.ndarray, y: np.ndarray, names: Sequence[str]) -> None:
    for group, name in enumerate(names):
        style = {"c": (BLUE, ORANGE, GREEN)[group], "marker": "os^"[group], "label": name}
        ax.scatter(*x[y == group].T, s=16, zorder=3, **style)


def logistic_regression(ax: Any) -> Facts:
    """An S-shaped curve turns the size of a cell nucleus into a probability."""
    from sklearn.datasets import load_breast_cancer
    from sklearn.linear_model import LogisticRegression

    data = load_breast_cancer()
    x, y = data.data[:, :1], 1 - data.target  # 1 is malignant here
    model = LogisticRegression().fit(x, y)
    line = np.linspace(x.min(), x.max(), 300)
    chance = model.predict_proba(line[:, None])[:, 1]
    for group, color, name in ((0, BLUE, "benign"), (1, ORANGE, "malignant")):
        ax.scatter(x[y == group], y[y == group], s=14, c=color, alpha=0.4, zorder=3, label=name)
    ax.plot(line, chance, color="black")
    half = float(-model.intercept_[0] / model.coef_[0, 0])
    ax.axvline(half, color=GREY, ls="--", lw=1)
    ax.axhline(0.5, color=GREY, ls="--", lw=1)
    ax.legend(fontsize=8, loc=(0.78, 0.2))
    ax.set(xlabel="mean radius of the cell nuclei", ylabel="probability of malignant")
    return {
        "half": half,
        "at_half": float(model.predict_proba([[half]])[0, 1]),
        "goes_up": bool((np.diff(chance) > 0).all()),
        "range": [float(chance.min()), float(chance.max())],
    }


def lasso(ax: Any) -> Facts:
    """A stronger penalty sets more weights to exactly zero."""
    from sklearn.linear_model import lasso_path

    x, y = _diabetes()
    strength, weights, _ = lasso_path(
        _standard(x), y - y.mean(), alphas=np.logspace(1.8, -1, 100), max_iter=10_000
    )
    strong = {"bmi": BLUE, "s5": ORANGE, "bp": GREEN}  # three colors can be told apart, ten cannot
    for name, row in zip(DIABETES_NAMES, weights, strict=True):
        ax.plot(strength, row, lw=2, color=strong.get(name, "#c3c8d0"), zorder=2 + (name in strong))
        if name in strong:
            ax.plot([], [], lw=2, color=strong[name], label=DIABETES_NAMES[name])
    ax.legend(fontsize=8, loc="upper right")
    ax.axhline(0, color="black", lw=0.6)
    ax.set(xscale="log", xlabel="strength of the penalty", ylabel="weight")
    used = (weights != 0).sum(0)  # the path goes from the strongest penalty to the weakest
    return {"features": len(weights), "used": used.tolist()}


def elastic_net(ax: Any) -> Facts:
    """Two blood values say nearly the same. Lasso drops one, Elastic-Net uses both."""
    from sklearn.linear_model import ElasticNet, Lasso

    x, y = _diabetes()
    x = _standard(x)
    weights = {
        "Lasso": Lasso(alpha=1).fit(x, y).coef_,
        "Elastic-Net": ElasticNet(alpha=1, l1_ratio=0.5).fit(x, y).coef_,
    }
    pair = [6, 7]  # s3 and s4: HDL, and total cholesterol divided by HDL
    for n, ((name, w), color) in enumerate(zip(weights.items(), (GREY, GREEN), strict=True)):
        ax.bar(np.arange(2) + 0.38 * n - 0.19, np.abs(w[pair]), 0.38, color=color, label=name)
    ax.set_xticks([0, 1], ["HDL", "cholesterol / HDL"])
    ax.set(ylabel="size of the weight")
    ax.legend(fontsize=8)
    facts: Facts = {name: w[pair].tolist() for name, w in weights.items()}
    return facts | {"correlation": float(np.corrcoef(x[:, pair].T)[0, 1])}


def probability_calibration(ax: Any) -> Facts:
    """Compare what the model says with what really happens."""
    from sklearn.calibration import CalibratedClassifierCV, calibration_curve
    from sklearn.datasets import load_digits
    from sklearn.metrics import brier_score_loss
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.naive_bayes import GaussianNB

    data = load_digits()
    x, y = data.data, (data.target == 8).astype(int)
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=1, label="perfect")
    facts = {}
    for name, model, color in (
        ("before", GaussianNB(var_smoothing=1e-2), ORANGE),
        ("after", CalibratedClassifierCV(GaussianNB(var_smoothing=1e-2), method="isotonic"), GREEN),
    ):
        said = cross_val_predict(model, x, y, cv=folds, method="predict_proba")[:, 1]
        real, mean = calibration_curve(y, said, n_bins=5, strategy="uniform")
        ax.plot(mean, real, "o-", ms=5, color=color, label=name)
        facts[name] = float(brier_score_loss(y, said))
    ax.legend(fontsize=8)
    ax.set(xlabel="the model says: it is an 8", ylabel="it really is an 8")
    return facts


def stochastic_gradient_descent(ax: Any) -> Facts:
    """Many small, noisy steps go down to the best place. SGDRegressor takes them one by one."""
    from sklearn.linear_model import SGDRegressor

    x, y = _diabetes("bmi", "s5")
    x, y = _standard(x), _standard(y)
    best = np.linalg.lstsq(x, y, rcond=None)[0]
    model = SGDRegressor(penalty=None, fit_intercept=False, learning_rate="constant", eta0=0.02)
    model.partial_fit(x[:1], y[:1])
    model.coef_ = np.array([-0.6, -0.6])
    path = [model.coef_.copy()]
    for patient in range(1, len(x)):
        model.partial_fit(x[[patient]], y[[patient]])
        path.append(model.coef_.copy())
    way = np.array(path)

    def loss(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return ((a[..., None] * x[:, 0] + b[..., None] * x[:, 1] - y) ** 2).mean(-1)

    a, b = np.meshgrid(np.linspace(-0.9, 1.2, 90), np.linspace(-0.9, 1.2, 90))
    ax.contour(a, b, loss(a, b), levels=12, colors=GREY, linewidths=0.7)
    ax.plot(*way.T, color=ORANGE, lw=1.2)
    ax.scatter(*way[0], c="black", s=30, zorder=4, label="start")
    ax.scatter(*best, c=GREEN, s=120, marker="*", zorder=5, label="best place")
    ax.legend(fontsize=8, loc="lower right")
    ax.set(xlabel="weight of the body mass index", ylabel="weight of a blood value")
    losses = loss(way[:, 0], way[:, 1])
    return {
        "start": float(losses[0]),
        "end": float(losses[-1]),
        "best": float(loss(best[:1], best[1:])[0]),
        "some_steps_go_up": bool((np.diff(losses) > 0).any()),
    }


def cross_decomposition(ax: Any) -> Facts:
    """Find the one direction in each of two tables that fit together best."""
    from sklearn.cross_decomposition import CCA
    from sklearn.datasets import load_linnerud

    data = load_linnerud()
    a, b = CCA(n_components=1).fit(data.target, data.data).transform(data.target, data.data)
    ax.scatter(a, b, s=18, c=BLUE)
    ax.set(xlabel="body: weight, waist, pulse", ylabel="sport: chin-ups, sit-ups, jumps")
    single = np.abs(np.corrcoef(data.target.T, data.data.T)[:3, 3:]).max()
    return {"together": float(np.corrcoef(a[:, 0], b[:, 0])[0, 1]), "best_single": float(single)}
