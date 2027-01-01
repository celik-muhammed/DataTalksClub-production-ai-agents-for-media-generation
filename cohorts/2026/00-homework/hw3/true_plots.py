"""Draw one correct plot for each machine-learning topic of the learn site, from real data.

An image model cannot draw a correct diagram. So scikit-learn computes every line here from real
measurements that come with scikit-learn, and Matplotlib draws it. Each plot names its data and the
official example that it follows.

Notes
-----
For users: ``python true_plots.py --out plots.png`` draws all 16 plots on one page. Free, no GPU and
no download: the data sets are part of scikit-learn.

For developers: each function draws on the given axes and returns the numbers that prove the plot.
The tests check these numbers. The code is our own. The examples were the model for the idea.

See Also
--------
covers.py : Puts a plot next to a cover picture.
test_true_plots.py : The tests.

References
----------
Examples: https://scikit-learn.org/stable/auto_examples/index.html
Data sets: https://scikit-learn.org/stable/datasets/toy_dataset.html
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

__all__ = ["PLOTS", "SOURCES", "page"]

BLUE, ORANGE, GREEN, GREY = "#0072b2", "#d55e00", "#009e73", "#8a8f98"  # readable if color-blind
LIGHT = ("#cfe4f2", "#f8dcc8", "#cdeadf")
SITE = "https://scikit-learn.org/stable/"
SPECIES = ("setosa", "versicolor", "virginica")

DIABETES_NAMES = {
    "age": "age", "sex": "sex", "bmi": "body mass index", "bp": "blood pressure",
    "s1": "cholesterol", "s2": "LDL", "s3": "HDL", "s4": "cholesterol / HDL",
    "s5": "triglycerides (log)", "s6": "blood sugar",
}  # fmt: skip

type Facts = dict[str, Any]


def _iris(first: int, second: int) -> tuple[np.ndarray, np.ndarray]:
    """Petal length and width of two species. They become group 0 and 1."""
    from sklearn.datasets import load_iris

    data = load_iris()
    rows = np.isin(data.target, (first, second))
    return data.data[rows][:, 2:], (data.target[rows] == second).astype(int)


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


def _petals(ax: Any, where: str = "upper left") -> None:
    ax.set(xlabel="petal length (cm)", ylabel="petal width (cm)")
    ax.legend(loc=where, fontsize=8)


def _grid(x: np.ndarray, edge: float = 0.5) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    low, high = x.min(0) - edge, x.max(0) + edge
    a, b = np.meshgrid(np.linspace(low[0], high[0], 200), np.linspace(low[1], high[1], 200))
    return a, b, np.c_[a.ravel(), b.ravel()]


def support_vector_machines(ax: Any) -> Facts:
    """Widest street between two species."""
    from sklearn.svm import SVC

    x, y = _iris(0, 1)
    model = SVC(kernel="linear", C=1000).fit(x, y)
    a, b, cells = _grid(x)
    ax.contour(
        a, b, model.decision_function(cells).reshape(a.shape), levels=[-1, 0, 1],
        colors=[GREY, "black", GREY], linestyles=["--", "-", "--"],
    )  # fmt: skip
    _points(ax, x, y, SPECIES[:2])
    ax.scatter(*model.support_vectors_.T, s=110, facecolors="none", edgecolors="black", zorder=4)
    _petals(ax)
    return {
        "right": float(model.score(x, y)),
        "smallest_distance": float(np.abs(model.decision_function(x)).min()),
        "support_vectors": len(model.support_vectors_),
    }


def discriminant_analysis(ax: Any) -> Facts:
    """One shared shape gives a straight border, two shapes give a curved one."""
    from sklearn.discriminant_analysis import (
        LinearDiscriminantAnalysis,
        QuadraticDiscriminantAnalysis,
    )

    x, y = _iris(1, 2)
    a, b, cells = _grid(x)
    facts = {}
    for name, model, style in (
        ("LDA", LinearDiscriminantAnalysis(), "-"),
        ("QDA", QuadraticDiscriminantAnalysis(), "--"),
    ):
        values = model.fit(x, y).decision_function(cells).reshape(a.shape)
        ax.contour(a, b, values, levels=[0], colors="black", linestyles=style)
        ax.plot([], [], "k" + style, label=name)
        # A plane has no second difference, so this is 0 only for a straight border.
        facts[name] = float(np.abs(np.diff(values, 2, axis=1)).max())
    _points(ax, x, y, SPECIES[1:])
    _petals(ax)
    return facts


def nearest_neighbors(ax: Any) -> Facts:
    """The five closest flowers decide."""
    from sklearn.neighbors import KNeighborsClassifier

    x, y = _iris(1, 2)
    new = np.array([[5.1, 1.65]])
    model = KNeighborsClassifier(n_neighbors=5).fit(x, y)
    far, which = model.kneighbors(new)
    _points(ax, x, y, SPECIES[1:])
    for i in which[0]:
        ax.plot(*np.vstack([new[0], x[i]]).T, color="black", lw=1)
    ax.scatter(*new.T, s=130, marker="*", c="black", zorder=5, label="new flower")
    _petals(ax)
    ax.set(xlim=(4.4, 5.8), ylim=(1.25, 2.25))
    return {
        "votes": [int(v) for v in y[which[0]]],
        "answer": int(model.predict(new)[0]),
        "farthest_neighbor": float(far.max()),
        "distances": np.linalg.norm(x - new, axis=1).tolist(),
    }


def decision_trees(ax: Any) -> Facts:
    """Two questions sort three species into boxes."""
    from matplotlib.colors import ListedColormap
    from sklearn.datasets import load_iris
    from sklearn.tree import DecisionTreeClassifier

    data = load_iris()
    x, y = data.data[:, 2:], data.target
    model = DecisionTreeClassifier(max_depth=2, random_state=0).fit(x, y)
    a, b, cells = _grid(x)
    boxes = model.predict(cells).reshape(a.shape)
    ax.pcolormesh(a, b, boxes, cmap=ListedColormap(LIGHT), shading="auto", rasterized=True)
    _points(ax, x, y, SPECIES)
    _petals(ax)
    cuts = model.tree_.threshold[model.tree_.feature >= 0]
    return {
        "right": float(model.score(x, y)),
        "cuts": cuts.tolist(),
        "boxes": int(model.get_n_leaves()),
    }


def naive_bayes(ax: Any) -> Facts:
    """Each feature is looked at on its own, so the ellipses are never tilted."""
    from matplotlib.patches import Ellipse
    from sklearn.naive_bayes import GaussianNB

    x, y = _iris(1, 2)
    model = GaussianNB().fit(x, y)
    _points(ax, x, y, SPECIES[1:])
    for mean, var, color in zip(model.theta_, model.var_, (BLUE, ORANGE), strict=True):
        for size in (2, 4):  # one and two standard deviations to each side
            ax.add_patch(Ellipse(mean, *(size * np.sqrt(var)), fill=False, edgecolor=color, lw=1.5))
    _petals(ax)
    inside = [float(np.corrcoef(x[y == g].T)[0, 1]) for g in (0, 1)]
    return {"right": float(model.score(x, y)), "real_correlation": inside}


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


def bayesian_regression(ax: Any) -> Facts:
    """A line with a band that shows how sure the model is about the slope."""
    from sklearn.linear_model import BayesianRidge

    x, y = _diabetes("bmi")
    x, y = x[:25], y[:25]  # few patients, so that one can see the doubt
    model = BayesianRidge().fit(x, y)
    line = np.linspace(10, 50, 200)[:, None]
    mean, std = model.predict(line, return_std=True)
    std = np.sqrt(std**2 - 1 / model.alpha_)  # only the doubt about the slope, without the noise
    ax.fill_between(line[:, 0], mean - 2 * std, mean + 2 * std, color=LIGHT[0])
    ax.plot(line[:, 0], mean, color="black")
    ax.scatter(x, y, s=16, c=BLUE, zorder=3)
    ax.set(xlabel="body mass index", ylabel="disease progression")
    return {"near": float(std[np.argmin(np.abs(line[:, 0] - x.mean()))]), "far": float(std[-1])}


def gaussian_processes(ax: Any) -> Facts:
    """Sure near the flowers that it knows, and unsure far away."""
    from sklearn.gaussian_process import GaussianProcessClassifier
    from sklearn.gaussian_process.kernels import RBF

    x, y = _iris(0, 1)
    model = GaussianProcessClassifier(10.0 * RBF(0.8), optimizer=None).fit(x, y)
    a, b, cells = _grid(x, edge=2.5)
    sure = np.abs(model.predict_proba(cells)[:, 1] - 0.5) + 0.5
    shade = ax.contourf(a, b, sure.reshape(a.shape), levels=np.linspace(0.5, 1, 11), cmap="Greys_r")
    ax.figure.colorbar(shade, ax=ax, label="how sure", ticks=[0.5, 0.75, 1])
    _points(ax, x, y, SPECIES[:2])
    _petals(ax)
    corner = model.predict_proba([[x[:, 0].max() + 2.5, x[:, 1].min() - 2.5]])[0].max()
    return {"at_flowers": float(model.predict_proba(x).max(1).mean()), "far_away": float(corner)}


def isotonic_regression(ax: Any) -> Facts:
    """The line may stay level or go up, but it never goes down."""
    from sklearn.isotonic import IsotonicRegression

    x, y = _diabetes("bmi")
    order = np.argsort(x[:, 0])
    x, y = x[order, 0], y[order]
    fitted = IsotonicRegression().fit_transform(x, y)
    ax.scatter(x, y, s=8, c=BLUE, alpha=0.5)
    ax.plot(x, fitted, color="black", lw=2)
    ax.set(xlabel="body mass index", ylabel="disease progression")
    steps = np.diff(fitted)
    return {
        "smallest_step": float(steps.min()),
        "level_steps": int((steps == 0).sum()),
        "data_goes_down": bool((np.diff(y) < 0).any()),
    }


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


def feature_selection(ax: Any) -> Facts:
    """Real measurements are kept, and columns of pure chance are dropped."""
    from sklearn.datasets import load_iris
    from sklearn.feature_selection import SelectKBest, f_classif

    data = load_iris()
    chance = np.random.default_rng(7).normal(size=(len(data.data), 4))
    chosen = SelectKBest(f_classif, k=4).fit(np.c_[data.data, chance], data.target)
    keep = chosen.get_support()
    names = ["sepal length", "sepal width", "petal length", "petal width"]
    names += [f"chance {n}" for n in range(1, 5)]
    ax.barh(names[::-1], chosen.scores_[::-1], color=np.where(keep, GREEN, GREY)[::-1])
    ax.tick_params(axis="y", labelsize=8)
    ax.set(xlabel="score (green is kept)", xscale="log")
    return {"kept": [names[i] for i in np.flatnonzero(keep)]}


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


def generalized_linear_models(ax: Any) -> Facts:
    """Counts are never below zero, and the curve respects that."""
    from sklearn.datasets import load_linnerud
    from sklearn.linear_model import LinearRegression, PoissonRegressor

    data = load_linnerud()
    x, y = data.target[:, 1:2], data.data[:, 0]  # waist, chin-ups
    line = np.linspace(x.min(), x.max() + 2, 200)[:, None]
    middle = x.mean()
    curve = PoissonRegressor(alpha=0, max_iter=1000).fit(x - middle, y).predict(line - middle)
    straight = LinearRegression().fit(x, y).predict(line)
    ax.scatter(x, y, s=18, c=BLUE, zorder=3)
    ax.plot(line, curve, color="black", label="Poisson model")
    ax.plot(line, straight, color=GREY, ls="--", label="straight line")
    ax.axhline(0, color="black", lw=0.6)
    ax.legend(fontsize=8)
    ax.set(xlabel="waist (inches)", ylabel="chin-ups")
    return {"curve_lowest": float(curve.min()), "straight_lowest": float(straight.min())}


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


PLOTS: dict[str, Callable[[Any], Facts]] = {
    "support-vector-machines": support_vector_machines,
    "lda-qda": discriminant_analysis,
    "nearest-neighbors": nearest_neighbors,
    "decision-trees": decision_trees,
    "naive-bayes": naive_bayes,
    "logistic-regression": logistic_regression,
    "lasso": lasso,
    "elastic-net": elastic_net,
    "bayesian-regression": bayesian_regression,
    "gaussian-processes": gaussian_processes,
    "isotonic-regression": isotonic_regression,
    "probability-calibration": probability_calibration,
    "feature-selection": feature_selection,
    "stochastic-gradient-descent": stochastic_gradient_descent,
    "generalized-linear-models": generalized_linear_models,
    "cross-decomposition": cross_decomposition,
}


IRIS, TWO_IRIS = "150 iris flowers", "100 iris flowers of two species"
DIABETES, CANCER = "442 patients with diabetes", "569 breast tumors"
DIGITS, LINNERUD = "1797 handwritten digits", "20 men in a fitness club"
# topic: (real data, page of scikit-learn that it follows)
SOURCES = {
    "support-vector-machines": (TWO_IRIS, "auto_examples/svm/plot_iris_svc.html"),
    "lda-qda": (TWO_IRIS, "auto_examples/classification/plot_lda_qda.html"),
    "nearest-neighbors": (TWO_IRIS, "auto_examples/neighbors/plot_classification.html"),
    "decision-trees": (IRIS, "auto_examples/tree/plot_iris_dtc.html"),
    "naive-bayes": (TWO_IRIS, "modules/naive_bayes.html"),  # the gallery has no example for it
    "logistic-regression": (CANCER, "auto_examples/classification/plot_classification_probability.html"),
    "lasso": (DIABETES, "auto_examples/linear_model/plot_lasso_lasso_lars_elasticnet_path.html"),
    "elastic-net": (DIABETES, "auto_examples/linear_model/plot_lasso_lasso_lars_elasticnet_path.html"),
    "bayesian-regression": ("25 patients with diabetes", "auto_examples/linear_model/plot_bayesian_ridge_curvefit.html"),
    "gaussian-processes": (TWO_IRIS, "auto_examples/gaussian_process/plot_gpc_iris.html"),
    "isotonic-regression": (DIABETES, "auto_examples/miscellaneous/plot_isotonic_regression.html"),
    "probability-calibration": (DIGITS, "auto_examples/calibration/plot_calibration_curve.html"),
    "feature-selection": (IRIS, "auto_examples/feature_selection/plot_feature_selection.html"),
    "stochastic-gradient-descent": (DIABETES, "auto_examples/linear_model/plot_sgd_iris.html"),
    "generalized-linear-models": (LINNERUD, "auto_examples/linear_model/plot_poisson_regression_non_normal_loss.html"),
    "cross-decomposition": (LINNERUD, "auto_examples/cross_decomposition/plot_compare_cross_decomposition.html"),
}  # fmt: skip


def page(path: Path) -> dict[str, Facts]:
    """Draw all plots on one page and return their numbers."""
    from matplotlib.figure import Figure

    figure = Figure(figsize=(16, 15), layout="constrained")
    axes = figure.subplots(4, 4).ravel()
    facts = {}
    for ax, (name, draw) in zip(axes, PLOTS.items(), strict=True):
        facts[name] = draw(ax)
        ax.set_title(name)
    figure.savefig(path, dpi=80)
    return facts


def main(argv: Sequence[str] | None = None) -> int:
    """Draw the page."""
    parser = argparse.ArgumentParser(description="Draw one true plot for each topic.")
    parser.add_argument("--out", type=Path, default=Path("plots.png"))
    parser.add_argument("--json", action="store_true", help="print the numbers of the plots")
    args = parser.parse_args(argv)
    facts = page(args.out)
    print(json.dumps(facts) if args.json else f"{args.out}: {len(facts)} plots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
