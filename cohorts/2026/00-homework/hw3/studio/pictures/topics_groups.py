"""Nine posters that look for groups, maps and unusual things without knowing the answers.

See Also
--------
poster_types.py : What a topic is.
real_data.py : The data.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Any

import numpy as np

from . import real_data as real
from .poster_types import Plot, Topic
from .topic_plots import COLORS, GROWERS, _bars, _ellipse, _wines
from .topics import DIGITS, WINES
from .true_plots import BLUE, GREEN, GREY, LIGHT, ORANGE, Facts, _points, _standard

type Draw = Callable[[Any], Facts]
PALE = "#c3c8d0"


def _pictures(ax: Any, rows: list[list[np.ndarray]], names: list[str], cmap: str = "Greys") -> None:
    """Show digit pictures in rows, with a name above each column."""
    wide = len(rows[0])
    for r, row in enumerate(rows):
        for c, picture in enumerate(row):
            ax.imshow(
                picture.reshape(8, 8), cmap=cmap, extent=(c * 9, c * 9 + 8, -r * 9, -r * 9 + 8)
            )
    for c, name in enumerate(names):
        ax.text(c * 9 + 4, 8.6, name, ha="center", va="bottom", fontsize=10)
    ax.set(xlim=(-0.5, wide * 9 - 0.5), ylim=(-9 * len(rows) + 8.5, 11), aspect="equal")
    ax.axis("off")


# Principal component analysis


@lru_cache
def _pca() -> Any:
    from sklearn.decomposition import PCA

    return PCA().fit(real.digits()[0])


def _digit_map(ax: Any, flat: np.ndarray, truth: np.ndarray, size: float) -> None:
    """Write each digit at its place. Three digits have a color, the others are grey."""
    strong = {0: BLUE, 4: ORANGE, 6: GREEN}
    for (a, b), digit in zip(flat, truth, strict=True):
        color = strong.get(int(digit), "#9aa1ac")
        ax.text(
            a, b, str(digit), fontsize=size, color=color, ha="center", va="center", clip_on=True
        )
    edge = 0.03 * np.ptp(flat, axis=0)
    low, high = flat.min(0) - edge, flat.max(0) + edge
    ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]))


def pca_map(ax: Any) -> Facts:
    """Put each digit on a flat map."""
    x, y = real.digits()
    flat = _pca().transform(x)[:, :2]
    _digit_map(ax, flat[:900], y[:900], 8)
    ax.set(xlabel="component 1", ylabel="component 2")
    return {"two": float(_pca().explained_variance_ratio_[:2].sum()), "before": x.shape[1]}


def pca_share(ax: Any) -> Facts:
    """Add up what the components keep."""
    share = np.cumsum(_pca().explained_variance_ratio_)
    need = int(np.argmax(share >= 0.9) + 1)
    ax.plot(np.arange(1, 65), 100 * share, color=BLUE, lw=2)
    ax.plot([need, need], [0, 90], color=GREY, ls="--", lw=1)
    ax.plot([0, need], [90, 90], color=GREY, ls="--", lw=1)
    ax.set(xlabel="components", ylabel="kept (%)", xlim=(0, 64), ylim=(0, 102))
    return {"need": need}


def pca_parts(ax: Any) -> Facts:
    """Show the first components as pictures."""
    parts = _pca().components_
    _pictures(ax, [list(parts[:3]), list(parts[3:6])], ["1", "2", "3"], cmap="RdBu_r")
    return {}


def pca_rebuild(ax: Any) -> Facts:
    """Rebuild two digits from a few components."""
    x, _ = real.digits()
    model, counts = _pca(), (2, 10, 30)
    rows = []
    for which in (0, 2):
        parts = model.transform(x[[which]])[0]
        rows.append([x[which], *(model.mean_ + parts[:n] @ model.components_[:n] for n in counts)])
    _pictures(ax, rows, ["real", *map(str, counts)])
    return {}


# K-means on a photo


@lru_cache
def _few_colors(name: str, count: int) -> tuple[np.ndarray, float]:
    """Return the photo with `count` colors, and the share of the color differences that it keeps."""
    from sklearn.cluster import KMeans

    photo = real.photo(name)
    pixels = photo.reshape(-1, 3)
    sample = np.random.default_rng(0).choice(pixels, 3000, replace=False)
    model = KMeans(count, n_init=3, random_state=0).fit(sample)
    small = model.cluster_centers_[model.predict(pixels)]
    lost = ((pixels - small) ** 2).sum() / ((pixels - pixels.mean(0)) ** 2).sum()
    return np.clip(small.reshape(photo.shape), 0, 1), float(1 - lost)


def photo_pair(ax: Any) -> Facts:
    """Show the photo beside its copy with 16 colors."""
    photo = real.photo("china.jpg")
    copy, kept = _few_colors("china.jpg", 16)
    high, wide = photo.shape[:2]
    ax.imshow(photo, extent=(0, wide, 0, high))
    ax.imshow(copy, extent=(wide * 1.05, wide * 2.05, 0, high))
    colors = len(np.unique((photo.reshape(-1, 3) * 255).round().astype(int), axis=0))
    ax.text(wide / 2, high * 1.03, f"the photo at half size: {colors:,} colors", ha="center", fontsize=11.5)
    ax.text(wide * 1.55, high * 1.03, "the copy: 16 colors", ha="center", fontsize=11.5)
    ax.set(xlim=(0, wide * 2.05), ylim=(0, high * 1.13), aspect="equal")
    ax.axis("off")
    return {"colors": colors, "kept": kept}


def photo_with(count: int, name: str = "china.jpg", label: bool = False) -> Draw:
    """Show the photo with this many colors."""

    def draw(ax: Any) -> Facts:
        copy, kept = _few_colors(name, count)
        ax.imshow(copy, aspect="auto" if label else "equal")
        ax.axis("off")
        return {"score": kept, "count": count}

    return draw


def photo_elbow(ax: Any) -> Facts:
    """Compare how much is kept with more and more colors."""
    counts = [2, 3, 4, 6, 8, 12, 16, 24]
    kept = [100 * _few_colors("china.jpg", n)[1] for n in counts]
    ax.plot(counts, kept, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="number of colors", ylabel="kept (%)")
    return {"four": kept[2], "sixteen": kept[6]}


# Hierarchical clustering


def _agreement(labels: np.ndarray, truth: np.ndarray) -> float:
    from sklearn.metrics import adjusted_rand_score

    return float(adjusted_rand_score(truth, labels))


@lru_cache
def _growth() -> tuple[np.ndarray, np.ndarray]:
    """Return the months, and how much each industry grew in the 12 months before, in percent."""
    months, _, jobs = real.industries()
    return months[12:], 100 * (jobs[12:] / jobs[:-12] - 1)


@lru_cache
def _job_tree(linkage: str) -> tuple[Any, np.ndarray]:
    """Return the model, and its joins in the form that SciPy draws."""
    from sklearn.cluster import AgglomerativeClustering

    model = AgglomerativeClustering(3, linkage=linkage, compute_distances=True)
    model.fit(_standard(_growth()[1]).T)
    size = len(model.labels_)
    count = np.ones(size + len(model.children_))
    for i, (a, b) in enumerate(model.children_):
        count[size + i] = count[a] + count[b]
    return model, np.c_[model.children_, model.distances_, count[size:]]


def job_tree(ax: Any) -> Facts:
    """Draw which industries join first."""
    from scipy.cluster.hierarchy import dendrogram

    _, names, _ = real.industries()
    model, links = _job_tree("ward")
    cut = float(model.distances_[-3:-1].mean())
    groups = model.labels_
    # A branch has the color of its group. Above the cut it is grey.
    size = len(groups)
    members = [{i} for i in range(size)]
    for a, b in model.children_:
        members.append(members[a] | members[b])

    def color(node: int) -> str:
        if links[node - size, 2] > cut:
            return GREY
        return COLORS[groups[min(members[node])]]

    dendrogram(links, ax=ax, labels=names, orientation="right", link_color_func=color)
    ax.axvline(cut, color="black", ls="--", lw=1)
    ax.set(xlabel="distance (dashed: cut here for 3 groups)")
    for line in ax.collections:
        line.set_linewidth(2)
    a, b = model.children_[0]
    return {"industries": size, "first": [names[a], names[b]], "groups": model.n_clusters_}


def job_groups(ax: Any) -> Facts:
    """Draw the mean growth of each group."""
    months, growth = _growth()
    _, names, _ = real.industries()
    labels = _job_tree("ward")[0].labels_
    low = []
    for group in range(3):
        inside = np.flatnonzero(labels == group)
        label = f"{len(inside)} industries" if len(inside) > 1 else names[inside[0]]
        mean = growth[:, inside].mean(1)
        ax.plot(months, mean, color=COLORS[group], lw=2, label=label)
        low.append(float(mean.min()))
    ax.axhline(0, color=GREY, lw=0.8)
    ax.set(ylabel="growth in 12 months (%)", ylim=(-34, None))
    ax.legend(loc="lower right", ncols=2)
    worst = int(np.argmin(growth.min(0)))
    return {"lowest": min(low), "worst": names[worst], "fall": float(growth.min())}


def job_linkage(ax: Any) -> Facts:
    """Compare how well the trees of four joining rules keep the distances."""
    from scipy.cluster.hierarchy import cophenet
    from scipy.spatial.distance import pdist

    far = pdist(_standard(_growth()[1]).T)
    ways = ("average", "complete", "single", "ward")
    score = np.array([cophenet(_job_tree(w)[1], far)[0] for w in ways])
    _bars(ax, list(ways), score, "{:.3f}")
    return {"best": ways[int(score.argmax())], "score": float(score.max())}


# DBSCAN

EARTH = 6371.0  # km


@lru_cache
def _dense(km: float, least: int = 10) -> np.ndarray:
    from sklearn.cluster import DBSCAN

    places = np.radians(real.airports())
    return DBSCAN(eps=km / EARTH, min_samples=least, metric="haversine").fit_predict(places)


def airport_map(ax: Any) -> Facts:
    """Color the three largest dense regions."""
    places, labels = real.airports(), _dense(40)
    sizes = np.bincount(labels[labels >= 0])
    north, east = places.T
    ax.scatter(east, north, s=3, c=PALE, lw=0, label="no group")
    small = (labels >= 0) & ~np.isin(labels, np.argsort(sizes)[::-1][:3])
    ax.scatter(east[small], north[small], s=5, c="#4a5160", lw=0, label="a small group")
    for place, (group, color) in enumerate(
        zip(np.argsort(sizes)[::-1][:3], COLORS, strict=True), 1
    ):
        mine = labels == group
        ax.scatter(
            east[mine], north[mine], s=7, c=color, lw=0, label=f"group {place}: {sizes[group]}"
        )
    ax.set(xlabel="longitude", ylabel="latitude", aspect=1.28)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), markerscale=2.5)
    return {"airports": len(places), "groups": len(sizes), "alone": float((labels < 0).mean()),
            "largest": int(sizes.max())}  # fmt: skip


def airport_distance(ax: Any) -> Facts:
    """Sort the airports by the distance to their tenth neighbor."""
    from sklearn.neighbors import NearestNeighbors

    places = np.radians(real.airports())
    far = (
        NearestNeighbors(n_neighbors=10, metric="haversine")
        .fit(places)
        .kneighbors(places)[0][:, -1]
    )
    far = np.sort(far * EARTH)
    ax.plot(100 * np.arange(len(far)) / len(far), far, color=BLUE, lw=2)
    ax.axhline(40, color=GREY, ls="--", lw=1)
    ax.set(xlabel="share of the airports (%)", ylabel="km to the tenth", ylim=(0, 200))
    return {"within": float((far <= 40).mean())}


def airport_groups(ax: Any) -> Facts:
    """Count the groups for different distances."""
    distances = [20, 30, 40, 50, 60, 80, 100]
    groups = [int(_dense(km).max() + 1) for km in distances]
    ax.plot(distances, groups, "o-", color=BLUE, lw=2, ms=5)
    ax.axvline(40, color=GREY, ls="--", lw=1)
    ax.set(xlabel="distance (km)", ylabel="groups", ylim=(0, None))
    return {"most": max(groups), "at_100": groups[-1]}


def airport_alone(ax: Any) -> Facts:
    """Count the airports outside of all groups."""
    distances = [20, 30, 40, 50, 60, 80, 100]
    alone = [100 * float((_dense(km) < 0).mean()) for km in distances]
    ax.plot(distances, alone, "o-", color=ORANGE, lw=2, ms=5)
    ax.axvline(40, color=GREY, ls="--", lw=1)
    ax.set(xlabel="distance (km)", ylabel="no group (%)", ylim=(0, 100))
    return {"at_100": alone[-1]}


# Gaussian mixture


@lru_cache
def _mixture(groups: int) -> Any:
    from sklearn.mixture import GaussianMixture

    return GaussianMixture(groups, n_init=5, random_state=0).fit(
        _wines("flavanoids", "color_intensity")[0]
    )


def _wine_axes(ax: Any) -> None:
    ax.set(xlabel="flavanoids", ylabel="color intensity")


def mixture_clouds(ax: Any) -> Facts:
    """Draw three clouds that were found without the growers."""
    x, truth = _wines("flavanoids", "color_intensity")
    model = _mixture(3)
    labels = model.predict(x)
    order = np.argsort(
        [-np.mean(truth[labels == g] == 0) + 2 * np.mean(truth[labels == g] == 2) for g in range(3)]
    )
    for place, group in enumerate(order):
        mine = x[labels == group]
        ax.scatter(*mine.T, s=18, c=COLORS[place], marker="os^"[place], label=f"cloud {place + 1}")
        _ellipse(ax, model.means_[group], model.covariances_[group], COLORS[place])
    _wine_axes(ax)
    ax.legend(loc="upper right")
    return {"score": _agreement(labels, truth), "unsure": int((model.predict_proba(x).max(1) < 0.8).sum()),
            "wines": len(x)}  # fmt: skip


def mixture_truth(ax: Any) -> Facts:
    """Show the real growers."""
    x, truth = _wines("flavanoids", "color_intensity")
    _points(ax, x, truth, GROWERS)
    for dots in ax.collections:
        dots.set_sizes([8])
    _wine_axes(ax)
    return {}


def mixture_count(ax: Any) -> Facts:
    """Let the BIC choose the number of clouds."""
    x, _ = _wines("flavanoids", "color_intensity")
    counts = np.arange(1, 8)
    bic = [_mixture(int(n)).bic(x) for n in counts]
    ax.plot(counts, bic, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="number of clouds", ylabel="BIC", xticks=counts)
    return {"best": int(counts[np.argmin(bic)])}


def mixture_doubt(ax: Any) -> Facts:
    """Mark the wines between two clouds."""
    x, _ = _wines("flavanoids", "color_intensity")
    sure = _mixture(3).predict_proba(x).max(1)
    low = sure < 0.8
    ax.scatter(*x[~low].T, s=8, c=PALE, lw=0)
    ax.scatter(*x[low].T, s=18, c=ORANGE, lw=0)
    _wine_axes(ax)
    return {"unsure": int(low.sum())}


# t-SNE


@lru_cache
def _tsne(perplexity: float) -> np.ndarray:
    from sklearn.manifold import TSNE

    return TSNE(perplexity=perplexity, init="pca", random_state=0, max_iter=500).fit_transform(
        real.digits()[0][:600]
    )


def tsne_map(perplexity: float, size: float) -> Draw:
    """Draw the map for this number of neighbors."""

    def draw(ax: Any) -> Facts:
        from sklearn.neighbors import KNeighborsClassifier

        flat, y = _tsne(perplexity), real.digits()[1][:600]
        _digit_map(ax, flat, y, size)
        ax.set(xticks=[], yticks=[])
        found = KNeighborsClassifier(1).fit(flat, y).kneighbors(return_distance=False)[:, 0]
        return {"score": float((y[found] == y).mean()), "digits": len(y), "perplexity": perplexity}

    return draw


# NMF


@lru_cache
def _parts(count: int) -> tuple[np.ndarray, np.ndarray, float]:
    from sklearn.decomposition import NMF

    x, _ = real.digits()
    model = NMF(count, init="nndsvda", max_iter=600, tol=1e-3, random_state=0)
    amounts = model.fit_transform(x)
    lost = ((x - amounts @ model.components_) ** 2).sum() / ((x - x.mean(0)) ** 2).sum()
    return amounts, model.components_, float(1 - lost)


def nmf_parts(ax: Any) -> Facts:
    """Show 16 parts of digits."""
    parts = _parts(16)[1]
    _pictures(ax, [list(parts[:8]), list(parts[8:])], [""] * 8)
    return {"parts": len(parts), "negative": int((parts < 0).sum()), "kept": _parts(16)[2]}


def nmf_rebuild(ax: Any) -> Facts:
    """Build one digit from its three strongest parts."""
    x, y = real.digits()
    which = 5
    amounts, parts, _ = _parts(16)
    top = np.argsort(amounts[which] * parts.sum(1))[::-1][:3]
    pictures = [
        x[which],
        *(amounts[which, i] * parts[i] for i in top),
        amounts[which, top] @ parts[top],
    ]
    _pictures(ax, [pictures], ["real", "part", "part", "part", "sum"])
    return {"digit": int(y[which])}


def nmf_share(ax: Any) -> Facts:
    """Compare different numbers of parts."""
    counts = [2, 4, 8, 16, 24]
    kept = [100 * _parts(n)[2] for n in counts]
    ax.plot(counts, kept, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="number of parts", ylabel="kept (%)")
    return {"last": kept[-1]}


# Unusual days


@lru_cache
def _odd_days() -> tuple[np.ndarray, np.ndarray]:
    """Return the values of each day and how unusual it is. 15 days are marked at the end."""
    from sklearn.ensemble import IsolationForest

    days = real.weather()
    x = np.c_[days["rain"], days["wind"], days["high"], days["low"]]
    return x, -IsolationForest(n_estimators=300, random_state=0).fit(x).score_samples(x)


def odd_days(ax: Any) -> Facts:
    """Mark the 15 most unusual days."""
    x, odd = _odd_days()
    top = np.argsort(odd)[::-1][:15]
    ax.scatter(x[:, 0], x[:, 1], s=9, c=PALE, lw=0, label="a day")
    ax.scatter(x[top, 0], x[top, 1], s=32, c=ORANGE, lw=0, label="the 15 most unusual")
    for i in top[:3]:
        date = str(real.weather()["date"][i])
        side = 1 if x[i, 0] < 10 else -1
        ax.annotate(date, x[i, :2], xytext=(6 * side, -4), textcoords="offset points",
                    ha="left" if side > 0 else "right", fontsize=10)  # fmt: skip
    ax.set(xlabel="rain (mm)", ylabel="wind (m/s)")
    ax.legend(loc="lower right")
    return {"days": len(x), "first": str(real.weather()["date"][top[0]]), "rain": float(x[top[0], 0]),
            "wind": float(x[top[0], 1])}  # fmt: skip


def odd_scores(ax: Any) -> Facts:
    """Show how unusual the days are."""
    _, odd = _odd_days()
    line = np.sort(odd)[-15]
    bins = np.linspace(odd.min(), odd.max(), 30)
    ax.hist(odd[odd < line], bins, color=PALE)
    ax.hist(odd[odd >= line], bins, color=ORANGE)
    ax.set(xlabel="score", ylabel="days", yscale="log")
    return {"line": float(line)}


def odd_months(ax: Any) -> Facts:
    """Count the unusual days in each month."""
    top = np.argsort(_odd_days()[1])[::-1][:15]
    months = real.weather()["date"].astype("datetime64[M]").astype(int) % 12
    counts = np.bincount(months[top], minlength=12)
    ax.bar(range(12), counts, 0.7, color=ORANGE)
    ax.set_xticks(range(12), list("JFMAMJJASOND"))
    ax.set(ylabel="unusual days")
    ax.yaxis.get_major_locator().set_params(integer=True)
    return {"winter": int(counts[[10, 11, 0, 1]].sum())}


def odd_twice(ax: Any) -> Facts:
    """Compare with a second method."""
    from sklearn.neighbors import LocalOutlierFactor

    x, odd = _odd_days()
    local = -LocalOutlierFactor(35).fit(_standard(x)).negative_outlier_factor_
    both = set(np.argsort(odd)[::-1][:15]) & set(np.argsort(local)[::-1][:15])
    ax.scatter(odd, local, s=6, c=PALE, lw=0)
    pick = sorted(both)
    ax.scatter(odd[pick], local[pick], s=18, c=ORANGE, lw=0)
    ax.set(xlabel="isolation forest", ylabel="local outlier factor")
    return {"both": len(both)}


# Kernel density


def _car_kilos() -> np.ndarray:
    return real.cars(complete=False)[0][:, [real.CAR_VALUES.index("weight")]]


def density(width: float | None) -> Draw:
    """Draw the density of the weight of the cars. None uses the best width."""

    def draw(ax: Any) -> Facts:
        from sklearn.neighbors import KernelDensity

        x = _car_kilos()
        used = _best_width() if width is None else width
        line = np.linspace(x.min() - 200, x.max() + 200, 600)[:, None]
        curve = np.exp(KernelDensity(bandwidth=used).fit(x).score_samples(line))
        ax.hist(x[:, 0], 30, density=True, color=LIGHT[0], ec="white")
        ax.plot(line, curve, color="black", lw=2)
        ax.set(xlabel="weight of a car (kg)", yticks=[])
        ax.spines["left"].set_visible(False)
        peaks = int(((curve[1:-1] > curve[:-2]) & (curve[1:-1] > curve[2:])).sum())
        return {
            "width": used,
            "peaks": peaks,
            "top": float(line[curve.argmax(), 0]),
            "days": len(x),
        }

    return draw


@lru_cache
def _widths() -> tuple[np.ndarray, np.ndarray]:
    from sklearn.model_selection import GridSearchCV, KFold
    from sklearn.neighbors import KernelDensity

    widths = np.geomspace(15, 600, 25)
    search = GridSearchCV(
        KernelDensity(), {"bandwidth": widths}, cv=KFold(5, shuffle=True, random_state=0)
    )
    search.fit(_car_kilos())
    return widths, search.cv_results_["mean_test_score"]


def _best_width() -> float:
    widths, score = _widths()
    return float(widths[score.argmax()])


def density_choice(ax: Any) -> Facts:
    """Let cross-validation choose the width."""
    widths, score = _widths()
    ax.plot(widths, score, color=BLUE, lw=2)
    ax.axvline(_best_width(), color=GREY, ls="--", lw=1)
    ax.set(xscale="log", xlabel="width (kg)", ylabel="score for new cars")
    ax.set_xticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
    ax.minorticks_off()
    return {"best": _best_width()}


GROUPS: dict[str, Topic] = {
    "pca": Topic(
        "Principal Component Analysis",
        "Turn many values into a few new ones that keep most of the differences.",
        "Real case: can we put handwritten digits on a flat map?",
        ("Goal", r"$\max_{\|w\|=1}\ \mathrm{Var}(Xw)\qquad X\approx T\,W^\top$"),
        (Plot("64 pixels become 2 numbers", pca_map),
         Plot("How much is kept?", pca_share, lambda f: f"{f['need']} components keep 90%"),
         Plot("The first 6 components", pca_parts, "red adds ink, blue takes it away"),
         Plot("Rebuild a digit", pca_rebuild, "from 2, 10 and 30 components")),
        lambda f: ((f"{f[0]['two']:.0%}", "kept by 2 components"),
                   (f"{f[1]['need']} of {f[0]['before']}", "components keep 90%"),
                   ("0", "labels used: it never saw the answers")),
        ("Large differences are important.", "The new values are straight mixes of the old ones."),
        ("Scale first if the units differ.", "PCA(0.9) keeps 90% by itself.",
         "Use it before slow models."),
        ("The new values are hard to name.", "A flat map hides most of the data."),
        DIGITS, "auto_examples/decomposition/plot_pca_iris.html",
    ),
    "k-means": Topic(
        "K-Means",
        "Put k centers into the data and move them until each one sits in its group.",
        "Real case: how few colors does a photo need?",
        ("Goal", r"$\min_{\mu_1,\dots,\mu_k}\ \sum_i\ \min_j\ \|x_i-\mu_j\|^2$"),
        (Plot("Each pixel gets the closest of 16 colors", photo_pair),
         Plot("2 colors", photo_with(2), lambda f: f"keeps {f['score']:.0%} of the differences"),
         Plot("4 colors", photo_with(4), lambda f: f"keeps {f['score']:.0%} of the differences"),
         Plot("How many are enough?", photo_elbow, "after the bend, more colors help little")),
        lambda f: ((f"{f[0]['colors']:,}", "colors in the photo at half size"),
                   ("16", "colors in the copy"),
                   (f"{f[0]['kept']:.1%}", "of the color differences kept")),
        ("Groups are round and have a similar size.", "You choose k."),
        ("Scale the features first.", "Look for the bend in the curve.",
         "Many rows: MiniBatchKMeans."),
        ("It always finds k groups, real or not.", "Far away points pull the centers."),
        real.CHINA, "auto_examples/cluster/plot_face_compress.html",
    ),
    "hierarchical-clustering": Topic(
        "Hierarchical Clustering",
        "Join the two closest groups, again and again, until one tree is left.",
        "Real case: which industries won and lost jobs together?",
        ("Ward", r"$\Delta(A,B)=\frac{|A|\,|B|}{|A|+|B|}\ \|\mu_A-\mu_B\|^2$"),
        (Plot("The family tree of 15 industries", job_tree),
         Plot("Three groups in the crisis", job_groups, lambda f: f"hardest hit: {f['worst']}, {f['fall']:.0f}%".replace("-", "−")),
         Plot("How true is the tree?", job_linkage, "link of real distances and tree distances, 1 is perfect")),
        lambda f: ((f"{f[0]['industries']}", "industries, compared by their growth"),
                   (f"{f[1]['fall']:.0f}%".replace("-", "−"), f"jobs in one year, {f[1]['worst']}"),
                   (f"{f[2]['score']:.2f}", f"best tree: joined by {f[2]['best']} distance")),
        ("Distances mean something, so scale first.",),
        ("Cut the tree where the lines are long.", "Draw the tree before you choose a number.",
         "Compare the joining rules."),
        ("Slow and hungry for memory with many rows.", "A wrong join is never undone."),
        real.JOBS, "auto_examples/cluster/plot_agglomerative_dendrogram.html",
    ),
    "dbscan": Topic(
        "DBSCAN",
        "A group is a place where many points are close together. The rest stays alone.",
        "Real case: where are airports close together?",
        ("Core point", r"$|\{\,y:\ d(x,y)\leq\varepsilon\,\}|\ \geq\ \mathrm{min\_samples}$"),
        (Plot("10 airports within 40 km make a dense place", airport_map),
         Plot("How far is the tenth?", airport_distance, lambda f: f"{f['within']:.0%} within 40 km"),
         Plot("How many groups?", airport_groups, "farther: the groups grow together"),
         Plot("Who stays alone?", airport_alone, "the share outside of all groups")),
        lambda f: ((f"{f[0]['groups']}", "groups, and nobody chose the number"),
                   (f"{f[0]['largest']}", "airports in the largest group"),
                   (f"{f[0]['alone']:.0%}", "of the airports are in no group")),
        ("All groups are about equally dense.",),
        ("Draw the distance to the tenth neighbor first.", "On the globe: metric haversine, in radians.",
         "Different densities: use HDBSCAN."),
        ("The distance changes everything.", "With many features distances say little."),
        real.AIRPORTS, "auto_examples/cluster/plot_dbscan.html",
    ),
    "gaussian-mixture": Topic(
        "Gaussian Mixture",
        "The data come from a few clouds. Find the clouds, and how sure each answer is.",
        "Real case: how many kinds of wine are there?",
        ("Model", r"$p(x)=\sum_{k=1}^{K}\pi_k\ \mathcal{N}(x\mid\mu_k,\Sigma_k)$"),
        (Plot("Three clouds, found without the growers", mixture_clouds),
         Plot("The real growers", mixture_truth, "the model never saw them"),
         Plot("How many clouds?", mixture_count, lambda f: f"lowest BIC: {f['best']} clouds"),
         Plot("Where is it unsure?", mixture_doubt, lambda f: f"{f['unsure']} wines below 80% sure")),
        lambda f: ((f"{f[2]['best']}", "clouds have the best BIC"),
                   (f"{f[0]['score']:.2f}", "match with the growers, 1 is perfect"),
                   (f"{f[0]['unsure']} of {f[0]['wines']}", "wines below 80% sure")),
        ("Each group is a bell-shaped cloud.",),
        ("Choose the number with the BIC.", "predict_proba tells how sure it is.",
         "Start several times: n_init."),
        ("A cloud is not always a real group.", "Many features need very much data."),
        WINES, "auto_examples/mixture/plot_gmm_selection.html",
    ),
    "t-sne": Topic(
        "t-SNE",
        "Draw a flat map where close neighbors stay close neighbors.",
        "Real case: which handwritten digits look alike?",
        ("Goal", r"$\min\ \mathrm{KL}(P\,\|\,Q)=\sum_{i\neq j}p_{ij}\,\log\frac{p_{ij}}{q_{ij}}$"),
        (Plot("600 digits find their places", tsne_map(30, 8.5)),
         Plot("It looks at 5 neighbors", tsne_map(5, 6), lambda f: f"{f['score']:.0%} stand beside an equal digit"),
         Plot("It looks at 100 neighbors", tsne_map(100, 6),
              lambda f: f"{f['score']:.0%} stand beside an equal digit")),
        lambda f: ((f"{f[0]['score']:.0%}", "stand beside an equal digit"),
                   ("64 to 2", "values for each digit"),
                   ("0", "labels used: it never saw the answers")),
        ("Small distances mean something.",),
        ("Try several perplexities.", "Many features: first PCA, then t-SNE.",
         "Use it to look, not to measure."),
        ("Distances between groups mean nothing.", "The size of a group means nothing."),
        "600 handwritten digits", "auto_examples/manifold/plot_t_sne_perplexity.html",
    ),
    "nmf": Topic(
        "Matrix Factorization, NMF",
        "Build everything from parts that can only be added, never taken away.",
        "Real case: which strokes make a handwritten digit?",
        ("Goal", r"$X\approx W\,H\qquad W\geq 0,\ \ H\geq 0$"),
        (Plot("16 parts that were found", nmf_parts),
         Plot("A digit is a sum of parts", nmf_rebuild, "its three strongest parts"),
         Plot("How many parts?", nmf_share, "share of the differences that is kept")),
        lambda f: ((f"{f[0]['parts']}", "parts for 1797 digits"),
                   (f"{f[0]['kept']:.0%}", "of the differences kept"),
                   (f"{f[0]['negative']}", "negative values in the parts")),
        ("All values are zero or more.", "Things are sums of parts."),
        ("Good for pictures, words and sounds.", "Parts are easier to read than PCA."),
        ("Another start can give other parts.", "You choose the number of parts."),
        DIGITS, "auto_examples/decomposition/plot_faces_decomposition.html",
    ),
    "isolation-forest": Topic(
        "Isolation Forest",
        "Cut the data at random. What is alone after a few cuts is unusual.",
        "Real case: which days had unusual weather in Seattle?",
        ("Score", r"$s(x)=2^{-E[h(x)]\,/\,c(n)}\qquad h:\ \mathrm{number\ of\ cuts}$"),
        (Plot("The 15 most unusual of 1461 days", odd_days),
         Plot("Most days are normal", odd_scores, "orange: the 15 days"),
         Plot("When do they happen?", odd_months, lambda f: f"{f['winter']} of 15 from November to February"),
         Plot("Ask a second method", odd_twice, lambda f: f"both agree on {f['both']} of 15")),
        lambda f: ((f[0]["first"], "the most unusual day"),
                   (f"{f[0]['rain']:.0f} mm", "rain on that day"),
                   (f"{f[0]['wind']:.1f} m/s", "wind on that day")),
        ("Unusual things are few and different.",),
        ("No scaling needed.", "You choose how many to mark.",
         "Look at each one: error or real event?"),
        ("Unusual is not the same as wrong.", "It does not know the season."),
        real.WEATHER, "auto_examples/ensemble/plot_isolation_forest.html",
    ),
    "kernel-density": Topic(
        "Kernel Density",
        "Put a small hill on each value and add up all the hills.",
        "Real case: how heavy is a car?",
        ("Density", r"$\hat{f}(x)=\frac{1}{n\,h}\ \sum_{i=1}^{n}K\left(\frac{x-x_i}{h}\right)$"),
        (Plot("398 cars and their density", density(None)),
         Plot("Too narrow", density(20), lambda f: f"width 20 kg: {f['peaks']} hills"),
         Plot("Too wide", density(500), "width 500 kg: the shape is lost"),
         Plot("The best width", density_choice, lambda f: f"cross-validation says {f['best']:.0f} kg")),
        lambda f: ((f"{f[0]['top']:.0f} kg", "the most common weight"),
                   (f"{f[3]['best']:.0f} kg", "best width of a hill"),
                   (f"{f[1]['peaks']}", "hills if the width is too small")),
        ("New values fall close to known ones.",),
        ("Choose the width with cross-validation.", "Better than a histogram: no edges of bins."),
        ("With many features it needs huge data.", "It gives a little chance to impossible values."),
        real.CARS, "auto_examples/neighbors/plot_kde_1d.html",
    ),
}  # fmt: skip
