"""Eight posters that compare nine ways to do one thing on the same real data.

See Also
--------
topics.py : Two more comparisons, for models.
poster_types.py : What a comparison is.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import lru_cache
from typing import Any

import numpy as np

from . import real_data as real
from .poster_types import Comparison, Plot
from .topic_plots import GROWERS, TUMORS, _scaled, _wines, answer_map, tumor_map
from .topics import DIGITS, WINES
from .topics import TUMORS as TUMOR_DATA
from .topics_groups import _agreement, _digit_map, photo_with
from .true_plots import BLUE, ORANGE, Facts, _standard

type Draw = Callable[[Any], Facts]


def _whole(facts: Facts) -> str:
    return f"{facts['score']:.0%}"


def _two(facts: Facts) -> str:
    return f"{facts['score']:.2f}".replace("-", "−")


def _best(plots: Sequence[Plot], facts: Sequence[Facts]) -> tuple[str, float, str, float]:
    """Return the title and the score of the best and of the worst panel."""
    score = [f["score"] for f in facts]
    high, low = int(np.argmax(score)), int(np.argmin(score))
    return plots[high].title, score[high], plots[low].title, score[low]


# Clustering


@lru_cache
def _flat_wines() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return 13 scaled values of each wine, a flat map of them, and the growers."""
    from sklearn.decomposition import PCA

    x, y = _wines()
    x = _standard(x)
    return x, PCA(2).fit_transform(x), y


def wine_groups(make: Callable[[], Any]) -> Draw:
    """Color the map by the groups that this method finds without knowing the growers."""

    def draw(ax: Any) -> Facts:
        x, flat, truth = _flat_wines()
        found = make().fit_predict(x)
        names, size = np.unique(found[found >= 0], return_counts=True)
        big = names[np.argsort(size)[::-1]][:3]
        # Each of the three largest groups gets the color of the grower it holds most often.
        color = dict.fromkeys(names, "#14213d") | {-1: "#c9ced8"}
        free = [BLUE, ORANGE, "#009e73"]
        for name in big:
            count = np.bincount(truth[found == name], minlength=3)
            pick = next(i for i in np.argsort(count)[::-1] if free[i])
            color[name], free[pick] = free[pick], ""
        ax.scatter(*flat.T, s=12, c=[color[g] for g in found], lw=0)
        ax.set(xticks=[], yticks=[])
        return {
            "score": _agreement(found, truth),
            "groups": len(names),
            "alone": int((found < 0).sum()),
        }

    return draw


def _nine_clusterings() -> tuple[Plot, ...]:
    from sklearn import cluster
    from sklearn.mixture import GaussianMixture

    def near() -> Any:
        return cluster.SpectralClustering(3, affinity="nearest_neighbors", random_state=0)

    def groups(f: Facts) -> str:
        left = f", {f['alone']} left alone" if f["alone"] else ""
        return f"{f['groups']} group{'s' * (f['groups'] != 1)}{left}"

    makers: tuple[tuple[str, Callable[[], Any]], ...] = (
        ("K-Means", lambda: cluster.KMeans(3, n_init=10, random_state=0)),
        ("Gaussian Mixture", lambda: GaussianMixture(3, covariance_type="diag", random_state=0)),
        ("Ward", lambda: cluster.AgglomerativeClustering(3)),
        ("Spectral", near),
        ("BIRCH", lambda: cluster.Birch(threshold=1.5, n_clusters=3)),
        ("Complete Link", lambda: cluster.AgglomerativeClustering(3, linkage="complete")),
        ("Average Link", lambda: cluster.AgglomerativeClustering(3, linkage="average")),
        ("DBSCAN", lambda: cluster.DBSCAN(2.2, min_samples=5)),
        ("HDBSCAN", lambda: cluster.HDBSCAN(min_cluster_size=8, copy=True)),
    )
    return tuple(Plot(name, wine_groups(make), groups) for name, make in makers)


# Flat maps


def digit_flat(make: Callable[[], Any]) -> Draw:
    """Press 64 gray values of each digit into two and test if the neighbors stay together."""

    def draw(ax: Any) -> Facts:
        from sklearn.model_selection import cross_val_score
        from sklearn.neighbors import KNeighborsClassifier

        x, y = real.digits()
        x, y = x[:600], y[:600]
        flat = make().fit_transform(x)
        _digit_map(ax, flat, y, 6)
        ax.set(xticks=[], yticks=[])
        return {"score": float(cross_val_score(KNeighborsClassifier(5), flat, y, cv=5).mean())}

    return draw


def _nine_maps() -> tuple[Plot, ...]:
    from sklearn import decomposition, manifold
    from sklearn.random_projection import GaussianRandomProjection

    def kernel() -> Any:
        return decomposition.KernelPCA(2, kernel="rbf", gamma=0.001)

    def distances() -> Any:
        import inspect

        # scikit-learn 1.8 gave MDS a new start and will change the default. Both are named here.
        known = inspect.signature(manifold.MDS).parameters
        new = {"init": "random"} if "init" in known else {}
        return manifold.MDS(2, n_init=1, random_state=0, **new)

    makers: tuple[tuple[str, str, Callable[[], Any]], ...] = (
        ("Random Projection", "two random mixes", lambda: GaussianRandomProjection(2, random_state=0)),
        ("PCA", "the two widest directions", lambda: decomposition.PCA(2)),
        ("NMF", "two parts to add up", lambda: decomposition.NMF(2, init="nndsvda", max_iter=1000)),
        ("Kernel PCA", "PCA with bent directions", kernel),
        ("MDS", "keeps the distances", distances),
        ("Isomap", "keeps the walking distances", lambda: manifold.Isomap(n_neighbors=10)),
        ("LLE", "each digit from its neighbors",
         lambda: manifold.LocallyLinearEmbedding(n_neighbors=15, random_state=0)),
        ("Spectral Embedding", "follows a net of neighbors",
         lambda: manifold.SpectralEmbedding(random_state=0)),
        ("t-SNE", "keeps only the close neighbors", lambda: manifold.TSNE(random_state=0, init="pca")),
    )  # fmt: skip
    return tuple(Plot(name, digit_flat(make), says) for name, says, make in makers)


# Settings


def _nine_settings() -> tuple[Plot, ...]:
    from sklearn.svm import SVC

    def make(cost: float, gamma: float) -> Callable[[], Any]:
        return lambda: SVC(C=cost, gamma=gamma)

    words = (
        {0.1: "soft", 1: "normal", 1000: "strict"},
        {0.1: "far view", 1: "normal view", 50: "short view"},
    )
    return tuple(
        Plot(f"C {c:g}, gamma {g:g}", tumor_map(make(c, g)), f"{words[0][c]}, {words[1][g]}")
        for c in words[0]
        for g in words[1]
    )


def _two_car_values() -> tuple[np.ndarray, np.ndarray]:
    """Return the weight (tonnes) and the engine size (liters) of each car, and where it comes from."""
    x = real.cars()[0][:, [real.CAR_VALUES.index("weight"), real.CAR_VALUES.index("engine size")]]
    return x / [1000, 1], real.car_origins()


def car_map(make: Callable[[], Any]) -> Draw:
    """Map the cars, and test the tree with engines that it never saw.

    The same engine is in many cars. If folds mix them, the tree knows the engine from the other
    folds, and the score is too good.
    """

    def draw(ax: Any) -> Facts:
        from sklearn.model_selection import StratifiedGroupKFold, cross_val_score

        facts = answer_map(make, _two_car_values, real.ORIGINS)(ax)
        x, y = _two_car_values()
        folds = StratifiedGroupKFold(5, shuffle=True, random_state=0)
        new = cross_val_score(make(), x, y, cv=folds, groups=x[:, 1])
        return facts | {"mixed": facts["score"], "score": float(new.mean())}

    return draw


def _nine_depths() -> tuple[Plot, ...]:
    from sklearn.tree import DecisionTreeClassifier

    def make(depth: int | None) -> Callable[[], Any]:
        return lambda: DecisionTreeClassifier(max_depth=depth, random_state=0)

    return tuple(
        Plot(
            "No limit" if d is None else f"Depth {d}",
            car_map(make(d)),
            lambda f: f"mixed folds say {f['mixed']:.0%}",
        )
        for d in (1, 2, 3, 4, 5, 6, 7, 8, None)
    )


# Scalers


def reshaped(make: Callable[[], Any] | None) -> Draw:
    """Draw the prices of the stocks after this step."""

    def draw(ax: Any) -> Facts:
        from scipy.stats import skew

        value = real.stock_prices()[:, None]
        if make:
            value = make().fit_transform(value)
        ax.hist(value[:, 0], 30, color=BLUE)
        ax.set(yticks=[])
        ax.locator_params(axis="x", nbins=4)
        ax.spines["left"].set_visible(False)
        return {
            "score": float(skew(value[:, 0])),
            "low": float(value.min()),
            "high": float(value.max()),
        }

    return draw


def _nine_scalers() -> tuple[Plot, ...]:
    from sklearn import preprocessing as p

    makers: tuple[tuple[str, str, Callable[[], Any] | None], ...] = (
        ("Raw", "prices in dollars", None),
        ("StandardScaler", "mean 0, spread 1", p.StandardScaler),
        ("MinMaxScaler", "from 0 to 1", p.MinMaxScaler),
        ("MaxAbsScaler", "the largest becomes 1", p.MaxAbsScaler),
        ("RobustScaler", "the middle half has size 1", p.RobustScaler),
        ("Logarithm", "for values above zero", lambda: p.FunctionTransformer(np.log)),
        ("Box-Cox", "finds its own power", lambda: p.PowerTransformer("box-cox")),
        ("Yeo-Johnson", "also for negative values", lambda: p.PowerTransformer("yeo-johnson")),
        ("QuantileTransformer", "forces the bell shape",
         lambda: p.QuantileTransformer(output_distribution="normal", n_quantiles=100)),
    )  # fmt: skip
    return tuple(Plot(name, reshaped(make), says) for name, says, make in makers)


# Single values


def one_sign(place: int) -> Draw:
    """Show how well one value of today tells if it rains tomorrow."""

    def draw(ax: Any) -> Facts:
        from sklearn.metrics import roc_auc_score

        x, rain, _, _ = real.rain_tomorrow()
        value = x[:, place]
        bins = np.linspace(*np.quantile(value, [0.005, 0.99]), 25)
        for wet, color in ((False, ORANGE), (True, BLUE)):
            ax.hist(
                value[rain == wet].clip(bins[0], bins[-1]),
                bins,
                density=True,
                color=color,
                alpha=0.6,
            )
        ax.set(yticks=[])
        ax.locator_params(axis="x", nbins=4)
        ax.spines["left"].set_visible(False)
        area = float(roc_auc_score(rain, value))
        return {"score": max(area, 1 - area), "more": area >= 0.5}

    return draw


def _nine_signs() -> tuple[Plot, ...]:
    units = ("mm", "mm", "°C", "°C", "mm", "°C", "m/s", "°C", "m/s")

    def words(unit: str) -> Callable[[Facts], str]:
        return lambda f: f"{'more' if f['more'] else 'less'} means rain ({unit})"

    return tuple(Plot(n, one_sign(i), words(units[i])) for i, n in enumerate(SIGNS))


SIGNS = (
    "Rain today", "Rain of three days", "Day minus night", "Warmest today", "Rain yesterday",
    "Coldest today", "Wind today", "Warmer than yesterday", "Windier than yesterday",
)  # fmt: skip


# Mistakes


@lru_cache
def _mistakes() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the wrongly read digits, the most certain first, and all answers."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict

    x, y = real.digits()
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    model = _scaled(LogisticRegression(max_iter=1000))
    chance = cross_val_predict(model, x, y, cv=folds, method="predict_proba")
    wrong = np.flatnonzero(chance.argmax(1) != y)
    return wrong[np.argsort(-chance[wrong].max(1))], chance.argmax(1), chance.max(1)


def mistake(place: int) -> Draw:
    """Show one wrongly read digit."""

    def draw(ax: Any) -> Facts:
        x, y = real.digits()
        order, answer, sure = _mistakes()
        i = order[place]
        ax.imshow(x[i].reshape(8, 8), cmap="Greys")
        ax.axis("off")
        return {"score": float(sure[i]), "real": int(y[i]), "answer": int(answer[i]),
                "wrong": len(order), "digits": len(y)}  # fmt: skip

    return draw


def _nine_mistakes() -> tuple[Plot, ...]:
    def words(f: Facts) -> str:
        return f"really a {f['real']}, the model says {f['answer']}"

    return tuple(Plot(f"Mistake {n}", mistake(n - 1), words) for n in range(1, 10))


def _nine_photos() -> tuple[Plot, ...]:
    return tuple(
        Plot(f"{n} colors", photo_with(n, "flower.jpg", label=True), "found with k-means")
        for n in (2, 3, 4, 6, 8, 12, 16, 32, 64)
    )


CLUSTERINGS, MAPS, VALUES = _nine_clusterings(), _nine_maps(), _nine_signs()
SETTINGS, DEPTHS = _nine_settings(), _nine_depths()

NINE: dict[str, Comparison] = {
    "nine-clusterings": Comparison(
        "9 Ways to Find Groups",
        "13 measurements of each wine. No method knows the growers. Grey: left alone.",
        "Real case: do the wines of three growers form groups by themselves?",
        CLUSTERINGS,
        "green number: match with the real growers, 1 is perfect and 0 is chance",
        lambda f: "{} matches the growers best ({:.2f}), {} worst ({:.2f}).".format(
            *_best(CLUSTERINGS, f)
        ).replace("-0", "−0"),
        WINES,
        "auto_examples/cluster/plot_cluster_comparison.html",
        GROWERS,
        number=_two,
    ),
    "nine-maps": Comparison(
        "9 Flat Maps of Handwriting",
        "64 gray values of each digit are pressed into two. The same digits should stay together.",
        "Real case: can a flat map keep the handwritten digits apart?",
        MAPS,
        "green number: the 5 neighbors on the map name the right digit",
        lambda f: "{} keeps {:.0%} of the digits with their kind, {} only {:.0%}.".format(
            *_best(MAPS, f)
        ),
        "the first 600 of 1797 handwritten digits",
        "auto_examples/manifold/plot_lle_digits.html",
        number=_whole,
    ),
    "nine-svm-settings": Comparison(
        "9 Settings of One Model",
        "The same support vector machine. C: how strict it is. Gamma: how short its view is.",
        "Real case: is this breast tumor benign or malignant?",
        SETTINGS,
        "green number: right for new tumors, 5-fold cross-validation",
        lambda f: (
            f"The strict model with a short view knows {f[8]['right']:.0%} of the known tumors, "
            f"but only {f[8]['score']:.0%} of new ones."
        ),
        TUMOR_DATA,
        "auto_examples/svm/plot_rbf_parameters.html",
        TUMORS,
    ),
    "nine-tree-depths": Comparison(
        "9 Depths of a Decision Tree",
        "Two values: weight and engine size. Each step deeper allows one more question.",
        "Real case: does this car come from the USA, from Europe or from Japan?",
        DEPTHS,
        "green number: right for cars with an engine that the tree never saw",
        lambda f: (
            f"Keep the same engine out of both folds: {f[8]['mixed']:.0%} was too good, "
            f"{f[8]['score']:.0%} is honest."
        ),
        "392 cars from 1970 to 1982",
        "auto_examples/model_selection/plot_cv_indices.html",
        real.ORIGINS,
    ),
    "nine-scalers": Comparison(
        "9 Ways to Prepare One Value",
        "Most prices are below 100 dollars, but one stock costs up to 707.",
        "Real case: how do you compare a stock of 20 dollars with one of 700?",
        _nine_scalers(),
        "green number: skewness, 0 means that both sides are equal",
        lambda f: (
            f"The four scalers do not change the shape (skewness {f[1]['score']:.1f}). "
            f"Box-Cox does ({f[6]['score']:.2f})."
        ),
        real.STOCKS,
        "auto_examples/preprocessing/plot_all_scaling.html",
        number=_two,
    ),
    "nine-signs-of-rain": Comparison(
        "9 Signs of Rain",
        "Each picture uses only one value that is known today. Values at the far end are cut.",
        "Real case: which single sign tells that it will rain tomorrow?",
        VALUES,
        "green number: area under the ROC curve, 1 is perfect and 0.5 is a coin",
        lambda f: "The best sign: {} ({:.2f}). The weakest: {} ({:.2f}).".format(
            *(w.lower() if isinstance(w, str) else w for w in _best(VALUES, f))
        ),
        real.WEATHER,
        "auto_examples/model_selection/plot_roc.html",
        ("rain", "dry"),
        number=_two,
    ),
    "nine-mistakes": Comparison(
        "9 Mistakes of a Good Model",
        "These are the wrong answers about which the model was most certain.",
        "Real case: would you have read these digits better?",
        _nine_mistakes(),
        "green number: how certain the model was",
        lambda f: (
            f"The model reads {1 - f[0]['wrong'] / f[0]['digits']:.0%} of {f[0]['digits']} digits right. "
            f"Look at the other {f[0]['wrong']} yourself."
        ),
        DIGITS,
        "auto_examples/classification/plot_digits_classification.html",
        number=_whole,
    ),
    "nine-photos": Comparison(
        "9 Versions of One Photo",
        "K-means finds the best few colors. Each pixel then takes the closest one.",
        "Real case: how few colors does a photo need?",
        _nine_photos(),
        "green number: share of the color differences that is kept",
        lambda f: (
            f"4 colors keep {f[2]['score']:.0%}, and 16 colors keep {f[6]['score']:.0%}. The eye sees more."
        ),
        real.FLOWER,
        "auto_examples/cluster/plot_face_compress.html",
        number=_whole,
    ),
}
