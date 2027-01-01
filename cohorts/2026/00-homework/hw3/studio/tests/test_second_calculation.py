"""Calculate numbers of the posters a second time, without the code that draws them.

The other tests ask the drawing code if it agrees with itself. This file loads the data on its own, calculates with plain
scikit-learn, and compares with the sentences that the voice reads. No GPU and no download.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("sklearn")

import numpy as np
from sklearn import datasets
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression, PoissonRegressor
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

vega = pytest.importorskip("vega_datasets").data

FOLDS = StratifiedKFold(5, shuffle=True, random_state=0)
RECORDS = Path(__file__).parents[1] / "records.jsonl"
TEXTS = {r["id"]: r["text"] for r in map(json.loads, RECORDS.read_text("utf-8").splitlines())}


def says(record: str, *sentences: str) -> None:
    for sentence in sentences:
        assert sentence.replace("-", "−") in TEXTS[record].replace("-", "−"), (record, sentence)


def test_the_sizes_of_the_data():
    cars, weather, airports = vega.cars(), vega.seattle_weather(), vega.airports()
    known = cars.Miles_per_Gallon.notna()
    inside = airports.latitude.between(24, 50) & airports.longitude.between(-125, -66)
    says("linear-regression", f"The data: {known.sum()} cars")
    says("nine-tree-depths", f"The data: {(known & cars.Horsepower.notna()).sum()} cars")
    says("time-series", f"The data: {len(weather)} days in Seattle, 2012 to 2015")
    says("dbscan", f"The data: {inside.sum()} airports")
    says(
        "nine-scalers",
        f"The data: {len(vega.stocks())} monthly prices of {vega.stocks().symbol.nunique()} stocks",
    )


def test_tumors():
    data = datasets.load_breast_cancer()
    x, sick = data.data, data.target == 0
    two = x[
        :, [list(data.feature_names).index(n) for n in ("worst radius", "worst concave points")]
    ]
    line = make_pipeline(StandardScaler(), SVC(kernel="linear"))
    guess = cross_val_predict(line, two, sick, cv=FOLDS)
    says(
        "support-vector-machines",
        f"Tumors hold the street: {line.fit(two, sick)[-1].n_support_.sum()} of {len(x)}.",
        f"Malignant tumors missed: {(sick & ~guess).sum()} of {sick.sum()}.",
        f"Right for new tumors: {(guess == sick).mean():.0%}.",
    )
    model = make_pipeline(StandardScaler(), LogisticRegression())
    chance = cross_val_predict(model, x, sick, cv=FOLDS, method="predict_proba")[:, 1]
    says(
        "logistic-regression",
        f"Right for new tumors, all 30 values: {((chance > 0.5) == sick).mean():.0%}.",
        f"Area under the curve, all 30 values: {roc_auc_score(sick, chance):.3f}.",
    )
    forest = cross_val_predict(RandomForestClassifier(200, random_state=0), x, sick, cv=FOLDS)
    says("random-forest", f"200 trees, all 30 values: {(forest == sick).mean():.0%}.")


def test_digits():
    x, y = datasets.load_digits(return_X_y=True)
    far = (x**2).sum(1)[:, None] + (x**2).sum(1) - 2 * x @ x.T
    np.fill_diagonal(far, np.inf)  # a digit is no neighbor of itself
    votes = [
        np.bincount(y[row], minlength=10).argmax() for row in np.argsort(far, 1, "stable")[:, :5]
    ]
    wrong = int((votes != y).sum())
    says(
        "nearest-neighbors",
        f"Digits read wrong: {wrong} of {len(y)}.",
        f"five neighbors: {1 - wrong / len(y):.1%}.",
    )
    kept = PCA().fit(x).explained_variance_ratio_.cumsum()
    says(
        "pca", f"Kept by 2 components: {kept[1]:.0%}.", f"keep 90%: {(kept < 0.9).sum() + 1} of 64."
    )
    guess = cross_val_predict(GaussianNB(var_smoothing=1e-3), x, y, cv=FOLDS)
    says(
        "confusion-matrix",
        f"Right, naive Bayes: {(guess == y).mean():.0%}.",
        f"A 1 was read as 8: {((y == 1) & (guess == 8)).sum()} times.",
        f"{(guess[y == 1] == 1).mean():.0%} of the digit 1 were found.",
    )


def test_cars():
    cars = vega.cars().dropna(subset=["Miles_per_Gallon"])
    folds = KFold(5, shuffle=True, random_state=0)
    weight = cars.Weight_in_lbs.to_numpy()[:, None] * 0.45359237 / 100
    slope = LinearRegression().fit(weight, cars.Miles_per_Gallon).coef_[0]
    alone = cross_val_score(LinearRegression(), weight, cars.Miles_per_Gallon, cv=folds).mean()
    cars = cars.dropna(subset=["Horsepower"])
    six = np.c_[
        cars[["Cylinders", "Displacement", "Horsepower", "Weight_in_lbs", "Acceleration"]],
        cars.Year.dt.year,
    ]
    both = cross_val_score(LinearRegression(), six, cars.Miles_per_Gallon, cv=folds).mean()
    says(
        "linear-regression",
        f"for each 100 kg: {slope:.1f}.",
        f"R² with the weight alone: {alone:.2f}.",
        f"R² with six values: {both:.2f}.",
    )


def test_weather():
    days = vega.seattle_weather()
    wettest = days[days.date == "2012-01-18"].iloc[0]
    says(
        "isolation-forest",
        f"Rain on that day: {wettest.precipitation:.0f} mm.",
        f"that day: {wettest.wind} m/s.",
    )
    days["rainy"] = days.precipitation > 0
    months = days.groupby(days.date.dt.to_period("M")).agg(
        rain=("rainy", "sum"), warm=("temp_max", "mean")
    )
    curve = PoissonRegressor(alpha=0, max_iter=1000).fit(months[["warm"]].to_numpy(), months.rain)
    cool, hot = curve.predict([[10], [25]])
    says(
        "generalized-linear-models",
        f"{cool:.0f} days with rain in a month with 10 °C",
        f"{hot:.0f} days with rain in a month with 25 °C",
    )
    snow = days.weather == "snow"
    says(
        "rare-cases",
        f"Days with snow: {snow.sum()} of {len(days)}.",
        f"always say no: {1 - snow.mean():.0%}.",
    )
    fair = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
    found = cross_val_predict(
        fair, days[["temp_max", "temp_min", "precipitation", "wind"]].to_numpy(), snow, cv=FOLDS
    )
    says("rare-cases", f"{found[snow].mean():.0%} of the snow days found, balanced.")


def test_the_link_between_two_days_is_without_the_season():
    """The sentence of the voice does not say it, only plot 4 does. With the season the link is 0.92."""
    days = vega.seattle_weather()
    left = days.temp_max - days.temp_max.groupby(days.date.dt.month).transform("mean")
    says("time-series", f"Link between a day and the next: {left.autocorr(1):.2f}.")
    assert days.temp_max.autocorr(1) == pytest.approx(0.92, abs=0.005)


def test_the_colors_are_those_of_the_photo_in_half_size():
    """The sentence of the voice does not say it. The photo in full size has 96,615 colors."""
    photo = datasets.load_sample_image("china.jpg")
    half, full = (len(np.unique(p.reshape(-1, 3), axis=0)) for p in (photo[::2, ::2], photo))
    says("k-means", f"Colors in the photo: {half:,}.")
    assert full == 96_615


def test_groups():
    places = vega.airports()[["latitude", "longitude"]].to_numpy()
    north, east = places.T
    places = places[(north > 24) & (north < 50) & (east > -125) & (east < -66)]
    group = DBSCAN(eps=40 / 6371, min_samples=10, metric="haversine").fit_predict(
        np.radians(places)
    )
    says(
        "dbscan",
        f"nobody chose the number: {group.max() + 1}.",
        f"Airports in the largest group: {np.bincount(group[group >= 0]).max()}.",
        f"{(group < 0).mean():.0%} of the airports are in no group.",
    )
    jobs = vega.us_employment().construction
    says("hierarchical-clustering", f"construction: {jobs.pct_change(12).min():.0%}.")
