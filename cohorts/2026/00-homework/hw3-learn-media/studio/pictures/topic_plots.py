"""Draw the plots of the posters that `true_plots.py` does not have yet.

Every line and every dot is computed by scikit-learn from real measurements that come with it. Nothing
is drawn by hand and nothing is simulated. Each poster answers one real question, for example: is
this breast tumor malignant?

Notes
-----
For users: you do not call this file. ``python -m studio draw`` uses it.

For developers: each function draws on the given axes and returns its numbers, like the functions in
`true_plots.py`. The posters print only these numbers, so a text can never differ from its plot.
Every score is a cross-validation score, unless its name says something else.

See Also
--------
true_plots.py : The main plot of most topics.
topics*.py : The words of the posters.
posters.py : The layout.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

from .true_plots import (
    BLUE,
    DIABETES_NAMES,
    GREEN,
    GREY,
    LIGHT,
    ORANGE,
    Facts,
    _diabetes,
    _points,
    _standard,
)

TUMORS = ("benign", "malignant")
GROWERS = ("grower 1", "grower 2", "grower 3")
COLORS = (BLUE, ORANGE, GREEN)
type Draw = Callable[[Any], Facts]
type Pair = tuple[np.ndarray, np.ndarray]


def _folds(shuffled: bool = True) -> Any:
    from sklearn.model_selection import KFold

    return KFold(5, shuffle=shuffled, random_state=0 if shuffled else None)


def _score(model: Any, x: np.ndarray, y: np.ndarray) -> float:
    """Return the mean score of 5-fold cross-validation (right answers, or R2 for numbers)."""
    from sklearn.base import is_classifier
    from sklearn.model_selection import StratifiedKFold, cross_val_score

    folds = StratifiedKFold(5, shuffle=True, random_state=0) if is_classifier(model) else _folds()
    return float(cross_val_score(model, x, y, cv=folds).mean())


def _tumors() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Return 30 measurements of 569 breast tumors. Group 1 is malignant here."""
    from sklearn.datasets import load_breast_cancer

    data = load_breast_cancer()
    return data.data, 1 - data.target, list(data.feature_names)


def _two_values() -> Pair:
    """Return the two measurements that a small tree asks for first."""
    x, y, names = _tumors()
    return x[:, [names.index("worst radius"), names.index("worst concave points")]], y


def _wines(*columns: str) -> Pair:
    """Return measurements of 178 Italian wines and which of three growers made them."""
    from sklearn.datasets import load_wine

    data = load_wine()
    wanted = columns or data.feature_names
    return data.data[:, [data.feature_names.index(c) for c in wanted]], data.target


def _cells(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return a fine grid over the points, with a small edge."""
    edge = 0.04 * np.ptp(x, axis=0)
    low, high = x.min(0) - edge, x.max(0) + edge
    a, b = np.meshgrid(np.linspace(low[0], high[0], 250), np.linspace(low[1], high[1], 250))
    return a, b, np.c_[a.ravel(), b.ravel()]


def _scaled(model: Any) -> Any:
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return make_pipeline(StandardScaler(), model)


def tumor_map(make: Callable[[], Any], axes: bool = False) -> Draw:
    """Map the tumors with a classifier. `make` returns a new model."""
    return answer_map(
        make, _two_values, TUMORS, ("worst radius", "worst concave points") if axes else ()
    )


def answer_map(
    make: Callable[[], Any],
    data: Callable[[], Pair],
    groups: tuple[str, ...],
    labels: tuple[str, ...] = (),
) -> Draw:
    """Color the plane by the answer of a classifier, for data with two values.

    `labels` names both axes. Without it the map is a small one without axes.
    """

    def draw(ax: Any) -> Facts:
        from matplotlib.colors import ListedColormap

        x, y = data()
        model = _scaled(make())
        score = _score(model, x, y)
        a, b, cells = _cells(x)
        answer = model.fit(x, y).predict(cells).reshape(a.shape)
        ax.pcolormesh(a, b, answer, cmap=ListedColormap(LIGHT[: len(groups)]), rasterized=True)
        _points(ax, x, y, groups)
        for dots in ax.collections[1:]:
            dots.set(sizes=[20 if labels else 7], linewidth=0)
        if labels:
            ax.set(xlabel=labels[0], ylabel=labels[1])
            ax.legend(loc="lower right")
        else:
            ax.set(xticks=[], yticks=[])
        return {"score": score, "right": float(model.score(x, y))}

    return draw


def _bars(ax: Any, names: list[str], values: np.ndarray, form: str = "{:.2f}") -> None:
    """Draw flat bars with the name above and the number at the end."""
    places = -np.arange(len(names))
    colors = [BLUE if v >= 0 else ORANGE for v in values]
    sizes = np.abs(values)
    ax.barh(places, sizes, 0.36, color=colors)
    for place, name, size, value in zip(places, names, sizes, values, strict=True):
        ax.text(0, place + 0.25, name, fontsize=10, va="bottom")
        ax.text(
            size + sizes.max() * 0.03,
            place,
            form.format(value).replace("-", "−"),
            fontsize=10,
            va="center",
        )
    ax.set(xlim=(0, sizes.max() * 1.25), ylim=(places[-1] - 0.35, 0.75))
    ax.axis("off")


# Support vector machines


def street(ax: Any) -> Facts:
    """Draw the street between benign and malignant tumors, and who holds it."""
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.svm import SVC

    x, y = _two_values()
    model = _scaled(SVC(kernel="linear"))
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    guess = cross_val_predict(model, x, y, cv=folds)
    a, b, cells = _cells(x)
    side = model.fit(x, y).decision_function(cells).reshape(a.shape)
    ax.contourf(a, b, side, levels=[-1, 1], colors=["#eceef2"])
    ax.contour(a, b, side, levels=[-1, 0, 1], colors=[GREY, "black", GREY],
               linestyles=["--", "-", "--"])  # fmt: skip
    _points(ax, x, y, TUMORS)
    hold = model[-1].support_
    ring = {"facecolors": "none", "edgecolors": "black", "linewidths": 0.8}
    ax.scatter(*x[hold].T, s=48, zorder=4, label="holds the street", **ring)
    ax.set(xlabel="worst radius", ylabel="worst concave points")
    ax.legend(loc="lower right")
    return {"tumors": len(x), "hold": len(hold), "score": float((guess == y).mean()),
            "missed": int(((guess == 0) & (y == 1)).sum()), "malignant": int(y.sum())}  # fmt: skip


def kernel(name: str) -> Draw:
    """Map a support vector machine with this kernel."""
    from sklearn.svm import SVC

    return tumor_map(lambda: SVC(kernel=name))


# LDA and QDA


def wine_map(ax: Any) -> Facts:
    """Press 13 measurements of a wine into two."""
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

    x, y = _wines()
    model = LinearDiscriminantAnalysis()
    score = _score(model, x, y)
    flat = model.fit(x, y).transform(x)
    _points(ax, flat, y, GROWERS)
    ax.set(xlabel="direction 1, mixed from 13 values", ylabel="direction 2")
    ax.legend(loc="lower right")
    return {"score": score, "wines": len(x), "before": x.shape[1], "after": flat.shape[1]}


def _ellipse(ax: Any, mean: np.ndarray, shape: np.ndarray, color: str) -> None:
    from matplotlib.patches import Ellipse

    size, axes = np.linalg.eigh(shape)
    angle = np.degrees(np.arctan2(*axes[::-1, 1]))
    for k in (2, 4):  # one and two standard deviations to each side
        width, height = k * np.sqrt(size[::-1])
        ax.add_patch(Ellipse(mean, width, height, angle=angle, fill=False, ec=color, lw=1.5))


def shapes(shared: bool) -> Draw:
    """Draw the shape that LDA (shared) or QDA (one for each grower) believes in."""

    def draw(ax: Any) -> Facts:
        from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as Lda
        from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis as Qda

        x, y = _wines("flavanoids", "color_intensity")
        options = {"store_covariance": True}
        model = Lda(**options) if shared else Qda(**options)
        score = _score(model, x, y)
        model.fit(x, y)
        found = [model.covariance_] * 3 if shared else model.covariance_
        _points(ax, x, y, GROWERS)
        for mean, shape, color in zip(model.means_, found, COLORS, strict=True):
            _ellipse(ax, mean, shape, color)
        ax.set(xlabel="flavanoids", ylabel="color intensity")
        return {"score": score, "same": bool(np.allclose(found[0], found[1]))}

    return draw


def wine_mistakes(model: str) -> Draw:
    """Count right and wrong answers for each grower, with all 13 values."""

    def draw(ax: Any) -> Facts:
        from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis
        from sklearn.naive_bayes import GaussianNB

        x, y = _wines()
        make = {"qda": QuadraticDiscriminantAnalysis, "bayes": GaussianNB}[model]
        return _confusion(ax, make(), x, y, ("1", "2", "3"), "grower")

    return draw


def _confusion(
    ax: Any, model: Any, x: np.ndarray, y: np.ndarray, names: tuple[str, ...], what: str
) -> Facts:
    from matplotlib.colors import LinearSegmentedColormap
    from sklearn.metrics import confusion_matrix
    from sklearn.model_selection import StratifiedKFold, cross_val_predict

    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    table = confusion_matrix(y, cross_val_predict(model, x, y, cv=folds))
    blues = LinearSegmentedColormap.from_list("blues", ["#ffffff", BLUE])
    ax.imshow(table, cmap=blues, aspect="auto")
    for (row, column), n in np.ndenumerate(table):
        dark = n > table.max() / 2
        ax.text(
            column,
            row,
            str(n),
            ha="center",
            va="center",
            fontsize=11,
            color="white" if dark else "black",
        )
    ax.set_xticks(range(len(names)), names)
    ax.set_yticks(range(len(names)), names)
    ax.set(xlabel=f"answer: {what}", ylabel=f"real {what}")
    ax.tick_params(length=0)
    return {"score": float(np.trace(table) / table.sum()), "wrong": int(table.sum() - np.trace(table)),
            "all": int(table.sum())}  # fmt: skip


# Nearest neighbors


def _digit_answers(k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the five closest digits of each digit (without itself), and the answer of k votes."""
    from sklearn.datasets import load_digits
    from sklearn.neighbors import NearestNeighbors

    data = load_digits()
    found = NearestNeighbors(n_neighbors=k).fit(data.data).kneighbors(return_distance=False)
    votes = np.array([np.bincount(data.target[row], minlength=10) for row in found])
    return found, votes.argmax(1)


def similar_digits(ax: Any) -> Facts:
    """Show two new digits, one right and one wrong, each with its five closest digits."""
    from sklearn.datasets import load_digits

    data = load_digits()
    found, answer = _digit_answers(5)
    wrong = np.flatnonzero(answer != data.target)
    shown = (int(np.flatnonzero((data.target == 4) & (answer == 4))[0]), int(wrong[0]))
    for row, which in enumerate(shown):
        bottom = -row * 11
        for place, one in enumerate((which, *found[which])):
            left = place * 9 + (2 if place else 0)
            ax.imshow(data.images[one], cmap="Greys", extent=(left, left + 8, bottom, bottom + 8))
            words = f"new: a {data.target[one]}" if place == 0 else str(data.target[one])
            ax.text(left + 4, bottom + 8.4, words, ha="center", fontsize=10.5)
        good = answer[which] == data.target[which]
        color = GREEN if good else ORANGE
        ax.text(
            57.5,
            bottom + 4,
            f"answer {answer[which]}: {'right' if good else 'wrong'}",
            fontsize=14,
            weight="bold",
            color=color,
            va="center",
        )
    ax.set(xlim=(-1, 74), ylim=(-12, 10.5), aspect="equal")
    ax.axis("off")
    return {"digits": len(answer), "wrong": len(wrong), "score": 1 - len(wrong) / len(answer),
            "shown": [int(answer[i] == data.target[i]) for i in shown]}  # fmt: skip


def digits_by_k(ax: Any) -> Facts:
    """Try different numbers of neighbors."""
    from sklearn.datasets import load_digits

    truth = load_digits().target
    ks = np.array([1, 3, 5, 7, 9, 13, 17, 25, 35, 50])
    score = np.array([(_digit_answers(int(k))[1] == truth).mean() for k in ks])
    ax.plot(ks, 100 * score, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="number of neighbors", ylabel="right (%)")
    return {"best": int(ks[score.argmax()]), "score": float(score.max()), "at_50": float(score[-1])}


def hard_digits(ax: Any) -> Facts:
    """Count the wrong answers for each digit."""
    from sklearn.datasets import load_digits

    truth = load_digits().target
    wrong = np.bincount(truth[_digit_answers(5)[1] != truth], minlength=10)
    ax.bar(range(10), wrong, 0.7, color=[ORANGE if n == wrong.max() else "#c3c8d0" for n in wrong])
    for place, n in enumerate(wrong):
        ax.text(place, n + 0.15, str(n), ha="center", fontsize=9)
    ax.set(xlabel="digit", xticks=range(10), yticks=[])
    ax.spines["left"].set_visible(False)
    return {"hardest": int(wrong.argmax()), "times": int(wrong.max())}


def digits_by_data(ax: Any) -> Facts:
    """Give the model more and more known digits."""
    from sklearn.datasets import load_digits
    from sklearn.model_selection import StratifiedKFold, learning_curve
    from sklearn.neighbors import KNeighborsClassifier

    data = load_digits()
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    sizes, _, new = learning_curve(
        KNeighborsClassifier(5), data.data, data.target, cv=folds, shuffle=True, random_state=0,
        train_sizes=[50, 100, 200, 400, 800, 1400],
    )  # fmt: skip
    score = new.mean(1)
    ax.plot(sizes, 100 * score, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="known digits", ylabel="right (%)")
    return {"first": int(sizes[0]), "first_score": float(score[0]), "last_score": float(score[-1])}


# Decision trees


def _tumor_tree() -> Any:
    from sklearn.tree import DecisionTreeClassifier

    x, y = _two_values()
    return DecisionTreeClassifier(max_depth=2, random_state=0).fit(x, y)


def tumor_boxes(ax: Any) -> Facts:
    """Two questions cut the plane into boxes."""
    from sklearn.tree import DecisionTreeClassifier

    facts = tumor_map(lambda: DecisionTreeClassifier(max_depth=2, random_state=0), axes=True)(ax)
    return facts | {"tumors": len(_two_values()[0])}


def tree_sketch(ax: Any) -> Facts:
    """Draw the questions of the same tree."""
    tree = _tumor_tree().tree_
    names = ("radius", "concave points")
    box = {"boxstyle": "round,pad=0.25", "ec": GREY}

    def node(i: int, at: float, level: int) -> None:
        share = tree.value[i][0]
        if tree.feature[i] < 0:
            group = int(share.argmax())
            text = f"{TUMORS[group]}\n{share[group]:.0%} of {tree.n_node_samples[i]}"
            color = LIGHT[group]
        else:
            digits = 2 - int(np.log10(tree.threshold[i]) > 0)
            text = f"{names[tree.feature[i]]}\n≤ {tree.threshold[i]:.{digits}f}?"
            color = "white"
            step = 0.25 if level == 0 else 0.125
            for child, side, word in (
                (tree.children_left[i], -1, "yes"),
                (tree.children_right[i], 1, "no"),
            ):
                there = at + side * step
                ax.plot([at, there], [-level, -level - 1], color=GREY, lw=1, zorder=1)
                if level == 0:
                    ax.text(at + side * 0.17, -0.42, word, fontsize=9, ha="center")
                node(child, there, level + 1)
        ax.text(at, -level, text, ha="center", va="center", fontsize=8, bbox=box | {"fc": color})

    node(0, 0.5, 0)
    ax.set(xlim=(0, 1), ylim=(-2.35, 0.35))
    ax.axis("off")
    return {"questions": int((tree.feature >= 0).sum()), "tumors": int(tree.n_node_samples[0]),
            "cuts": tree.threshold[tree.feature >= 0].tolist()}  # fmt: skip


def tree_depth(ax: Any) -> Facts:
    """Compare known and new tumors while the tree grows."""
    from sklearn.datasets import load_breast_cancer
    from sklearn.model_selection import StratifiedKFold, validation_curve
    from sklearn.tree import DecisionTreeClassifier

    data, depths = load_breast_cancer(), np.arange(1, 11)
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    known, new = (
        s.mean(1)
        for s in validation_curve(
            DecisionTreeClassifier(random_state=0), data.data, data.target,
            param_name="max_depth", param_range=depths, cv=folds,
        )
    )  # fmt: skip
    ax.plot(depths, 100 * known, color=GREY, lw=2, label="known tumors")
    ax.plot(depths, 100 * new, color=BLUE, lw=2, label="new tumors")
    ax.legend(loc="lower right")
    ax.set(xlabel="depth of the tree", ylabel="right (%)", xticks=depths[1::2], ylim=(82, 101))
    best = int(new.argmax())
    return {"depth": int(depths[best]), "score": float(new[best]), "known_end": float(known[-1]),
            "new_end": float(new[-1])}  # fmt: skip


def tree_features(ax: Any) -> Facts:
    """Measure how much a small tree uses each measurement of a tumor."""
    from sklearn.datasets import load_breast_cancer
    from sklearn.tree import DecisionTreeClassifier

    data = load_breast_cancer()
    model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(data.data, data.target)
    top = np.argsort(model.feature_importances_)[::-1][:4]
    _bars(ax, [data.feature_names[i] for i in top], model.feature_importances_[top])
    used = int((model.feature_importances_ > 0).sum())
    return {
        "used": used,
        "of": len(data.feature_names),
        "first": float(model.feature_importances_[top[0]]),
    }


# Naive Bayes


def wine_clouds(ax: Any) -> Facts:
    """Each value is looked at on its own, so the clouds are never tilted."""
    from sklearn.naive_bayes import GaussianNB

    x, y = _wines("flavanoids", "color_intensity")
    model = GaussianNB().fit(x, y)
    _points(ax, x, y, GROWERS)
    for mean, var, color in zip(model.theta_, model.var_, COLORS, strict=True):
        _ellipse(ax, mean, np.diag(var), color)
    ax.set(xlabel="flavanoids", ylabel="color intensity")
    ax.legend(loc="upper right")
    links = [float(np.corrcoef(x[y == g].T)[0, 1]) for g in range(3)]
    return {"links": links, "strongest": max(links, key=abs), "wines": len(x)}


def bells(name: str) -> Draw:
    """Draw the bell curve of one value for each grower, over the real wines."""

    def draw(ax: Any) -> Facts:
        from scipy.stats import norm
        from sklearn.naive_bayes import GaussianNB

        x, y = _wines(name)
        model = GaussianNB()
        score = _score(model, x, y)
        model.fit(x, y)
        line = np.linspace(x.min(), x.max(), 300)
        for group, color in enumerate(COLORS):
            ax.hist(x[y == group], 12, density=True, color=LIGHT[group], ec="white", alpha=0.8)
            curve = norm.pdf(line, model.theta_[group, 0], np.sqrt(model.var_[group, 0]))
            ax.plot(line, curve, color=color, lw=2)
        ax.set(xlabel=name.replace("_", " "), yticks=[])
        ax.spines["left"].set_visible(False)
        return {"score": score}

    return draw


# Logistic regression


def _tumor_chances(columns: int | None) -> tuple[np.ndarray, np.ndarray]:
    """Return the truth, and a chance for each tumor by a model that never saw this tumor."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    x, y, _ = _tumors()
    model = make_pipeline(StandardScaler(), LogisticRegression())
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    return y, cross_val_predict(model, x[:, :columns], y, cv=folds, method="predict_proba")[:, 1]


def threshold(ax: Any) -> Facts:
    """Count both mistakes for every threshold."""
    y, chance = _tumor_chances(1)
    line = np.linspace(0.02, 0.98, 97)
    missed = np.array([((chance < t) & (y == 1)).sum() for t in line])
    alarms = np.array([((chance >= t) & (y == 0)).sum() for t in line])
    ax.plot(line, missed, color=ORANGE, lw=2)
    ax.plot(line, alarms, color=BLUE, lw=2)
    ax.axvline(0.5, ymax=0.6, color=GREY, ls="--", lw=1)
    ax.text(0.98, 150, "missed tumors", ha="right", fontsize=10)
    ax.text(0.12, 172, "false alarms", fontsize=10)
    ax.set(xlabel="threshold", ylabel="tumors", ylim=(0, 200))
    middle = int(np.argmin(np.abs(line - 0.5)))
    return {"missed": int(missed[middle]), "alarms": int(alarms[middle])}


def roc(ax: Any) -> Facts:
    """Compare one measurement with all 30."""
    from sklearn.metrics import roc_auc_score, roc_curve

    facts: Facts = {}
    for name, columns, color in (("all 30", None, BLUE), ("radius only", 1, ORANGE)):
        y, chance = _tumor_chances(columns)
        wrong, found, _ = roc_curve(y, chance)
        facts[name] = float(roc_auc_score(y, chance))
        if columns is None:
            facts["score"] = float(((chance >= 0.5) == y).mean())
        ax.plot(wrong, found, color=color, lw=2, label=f"{name}: {facts[name]:.3f}")
    ax.legend(loc="lower right", title="area under the curve")
    ax.set(xlabel="false alarms", ylabel="found tumors", xticks=[0, 0.5, 1], yticks=[0, 0.5, 1])
    return facts


def tumor_weights(ax: Any) -> Facts:
    """Show the four strongest weights after scaling."""
    from sklearn.linear_model import LogisticRegression

    x, y, names = _tumors()
    weights = LogisticRegression().fit(_standard(x), y).coef_[0]
    top = np.argsort(np.abs(weights))[::-1][:4]
    _bars(ax, [names[i] for i in top], weights[top], "{:+.2f}")
    return {"strongest": names[top[0]], "factor": float(np.exp(weights[top[0]]))}


# Lasso


def _lasso_cv() -> tuple[Any, np.ndarray, np.ndarray]:
    from sklearn.linear_model import LassoCV

    x, y = _diabetes()
    x = _standard(x)
    return LassoCV(alphas=np.logspace(1.6, -1.5, 80), cv=_folds(), max_iter=10_000).fit(x, y), x, y


def lasso_error(ax: Any) -> Facts:
    """Let cross-validation choose the strength."""
    model, _, _ = _lasso_cv()
    error = np.sqrt(model.mse_path_.mean(1))
    ax.plot(model.alphas_, error, color=BLUE, lw=2)
    ax.axvline(model.alpha_, color=GREY, ls="--", lw=1)
    ax.set(xscale="log", xlabel="strength of the penalty", ylabel="typical error")
    return {
        "strength": float(model.alpha_),
        "error": float(error.min()),
        "worst": float(error.max()),
    }


def lasso_kept(ax: Any) -> Facts:
    """Count the features that are left."""
    from sklearn.linear_model import lasso_path

    model, x, y = _lasso_cv()
    strength, weights, _ = lasso_path(x, y - y.mean(), alphas=model.alphas_, max_iter=10_000)
    left = (weights != 0).sum(0)
    ax.step(strength, left, color=BLUE, lw=2, where="mid")
    ax.axvline(model.alpha_, color=GREY, ls="--", lw=1)
    ax.set(
        xscale="log", xlabel="strength of the penalty", ylabel="features left", yticks=[0, 5, 10]
    )
    return {"kept": int((model.coef_ != 0).sum()), "of": x.shape[1]}


def lasso_weights(ax: Any) -> Facts:
    """Compare the weights with and without the penalty."""
    from sklearn.linear_model import LinearRegression

    model, x, y = _lasso_cv()
    plain = LinearRegression().fit(x, y).coef_
    columns = [4, 5, 6, 7]  # the blood fats, which say nearly the same
    for shift, weights, color, name in (
        (-0.19, plain, GREY, "no penalty"),
        (0.19, model.coef_, BLUE, "Lasso"),
    ):
        ax.bar(np.arange(4) + shift, weights[columns], 0.34, color=color, label=name)
    ax.axhline(0, color="black", lw=0.6)
    names = list(DIABETES_NAMES.values())
    short = [
        names[i].replace("cholesterol / HDL", "ratio").replace("cholesterol", "chol.")
        for i in columns
    ]
    ax.set_xticks(range(4), short)
    ax.set(ylabel="weight")
    ax.legend(loc="lower right")
    return {"plain": plain[columns].tolist(), "lasso": model.coef_[columns].tolist()}


# Gaussian processes


def _by_bmi() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean disease progression for each whole body mass index, and how unsure each mean is."""
    x, y = _diabetes("bmi")
    whole = np.floor(x[:, 0])
    groups = [(b + 0.5, y[whole == b]) for b in np.unique(whole) if (whole == b).sum() >= 5]
    places = np.array([b for b, _ in groups])
    means = np.array([v.mean() for _, v in groups])
    return places, means, np.array([v.std(ddof=1) / np.sqrt(len(v)) for _, v in groups])


def _process(length: float | None) -> tuple[Any, float, float]:
    """Fit the process. A fixed length keeps the height that the data chose, to be comparable."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel

    x, y, doubt = _by_bmi()
    middle, size = y.mean(), y.std()
    if length is None:
        shape = ConstantKernel(1.0, (0.1, 100)) * RBF(5, (1, 100))
    else:
        height = _process(None)[0].kernel_.k1.constant_value
        shape = ConstantKernel(height, "fixed") * RBF(length, "fixed")
    model = GaussianProcessRegressor(shape, alpha=(doubt / size) ** 2, random_state=0)
    return model.fit(x[:, None], (y - middle) / size), middle, size


def process(length: float | None) -> Draw:
    """Draw a Gaussian process with this length scale. None lets the data choose it."""

    def draw(ax: Any) -> Facts:
        x, y, _ = _by_bmi()
        model, middle, size = _process(length)
        line = np.linspace(x.min() - 4, x.max() + 8, 300)
        mean, std = (v * size for v in model.predict(line[:, None], return_std=True))
        mean += middle
        ax.fill_between(line, mean - 2 * std, mean + 2 * std, color=LIGHT[0], lw=0)
        ax.plot(line, mean, color="black", lw=1.6)
        ax.scatter(x, y, s=16, c=BLUE, zorder=3)
        ax.set(xlabel="body mass index", ylabel="progression", ylim=(0, 400))
        return {"length": float(model.kernel_.k2.length_scale), "groups": len(x),
                "middle": float(2 * std.min()), "edge": float(2 * std[-1]),
                "fit": float(model.log_marginal_likelihood_value_)}  # fmt: skip

    return draw


def length_choice(ax: Any) -> Facts:
    """Compare how well each length explains the patients."""
    lengths = np.geomspace(3, 100, 40)
    fits = np.array([_process(float(v))[0].log_marginal_likelihood_value_ for v in lengths])
    ax.plot(lengths, fits, color=BLUE, lw=2)
    ax.set(xscale="log", xlabel="length of the kernel", ylabel="log likelihood")
    ax.set_xticks([3, 10, 30, 100], ["3", "10", "30", "100"])
    ax.minorticks_off()
    return {"best": float(lengths[fits.argmax()])}


# Nine models, one data set


def regressor(make: Callable[[], Any]) -> Draw:
    """Draw the line of a regressor through the patients."""

    def draw(ax: Any) -> Facts:
        x, y = _diabetes("bmi")
        model = make()
        score = _score(model, x, y)
        line = np.linspace(x.min(), x.max(), 400)[:, None]
        ax.scatter(x, y, s=7, c=BLUE, alpha=0.3, lw=0)
        ax.plot(line, model.fit(x, y).predict(line), color="black", lw=2)
        ax.set(xticks=[], yticks=[])
        return {"score": score, "right": float(model.score(x, y))}

    return draw
