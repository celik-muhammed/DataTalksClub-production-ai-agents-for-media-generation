"""Ten posters about lines, curves and probabilities: the plots and their words.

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
from . import true_plots as tp
from .poster_types import Plot, Topic
from .topic_plots import _bars, _folds, _scaled, _score
from .topics import DIGITS, PATIENTS
from .true_plots import BLUE, GREEN, GREY, LIGHT, ORANGE, Facts, _diabetes, _standard

type Draw = Callable[[Any], Facts]
MEN = "20 men in a fitness club"
WEIGHT = real.CAR_VALUES.index("weight")


def _cars_by_weight() -> tuple[np.ndarray, np.ndarray]:
    """Return the weight in tonnes and the miles per gallon."""
    x, y, _ = real.cars(complete=False)
    return x[:, [WEIGHT]] / 1000, y


def _car_axes(ax: Any) -> None:
    ax.set(xlabel="weight (tonnes)", ylabel="miles per gallon")


# Linear regression


def car_line(ax: Any) -> Facts:
    """Draw the best straight line, and the error of some cars."""
    from sklearn.linear_model import LinearRegression

    x, y = _cars_by_weight()
    model = LinearRegression().fit(x, y)
    guess = model.predict(x)
    for i in range(0, len(x), 9):
        ax.plot([x[i, 0]] * 2, [y[i], guess[i]], color=ORANGE, lw=1)
    ax.plot([], [], color=ORANGE, lw=1, label="error of a car")
    ax.scatter(x, y, s=12, c=BLUE, alpha=0.6, lw=0, label="a car")
    ends = np.array([[x.min()], [x.max()]])
    ax.plot(ends, model.predict(ends), color="black", lw=2, label="best line")
    ax.legend(loc="upper right")
    _car_axes(ax)
    return {"per_100_kg": float(model.coef_[0] / 10), "score": _score(LinearRegression(), x, y)}


def car_errors(ax: Any) -> Facts:
    """Show what the line leaves over."""
    from sklearn.linear_model import LinearRegression

    x, y = _cars_by_weight()
    left = y - LinearRegression().fit(x, y).predict(x)
    ax.scatter(x, left, s=6, c=BLUE, alpha=0.5, lw=0)
    ax.axhline(0, color="black", lw=1)
    edges = np.quantile(x, np.linspace(0, 1, 7))
    middle = [
        left[(x[:, 0] >= a) & (x[:, 0] <= b)].mean() for a, b in zip(edges, edges[1:], strict=False)
    ]
    ax.plot((edges[1:] + edges[:-1]) / 2, middle, color=ORANGE, lw=2)
    ax.set(xlabel="weight (tonnes)", ylabel="error")
    return {
        "ends_above": bool(middle[0] > 0 and middle[-1] > 0),
        "middle_below": bool(min(middle) < 0),
    }


def car_guesses(ax: Any) -> Facts:
    """Compare guesses for new cars, from all six values, with the truth."""
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import cross_val_predict

    x, y, _ = real.cars()
    guess = cross_val_predict(LinearRegression(), x, y, cv=_folds())
    ax.plot([8, 47], [8, 47], color=GREY, ls="--", lw=1)
    ax.scatter(guess, y, s=6, c=BLUE, alpha=0.5, lw=0)
    ax.set(xlabel="guess", ylabel="real")
    return {"score": _score(LinearRegression(), x, y), "error": float(np.abs(guess - y).mean())}


def car_weights(ax: Any) -> Facts:
    """Show the four strongest weights after scaling."""
    from sklearn.linear_model import LinearRegression

    x, y, _ = real.cars()
    weights = LinearRegression().fit(_standard(x), y).coef_
    top = np.argsort(np.abs(weights))[::-1][:4]
    _bars(ax, [real.CAR_VALUES[i] for i in top], weights[top], "{:+.1f}")
    return {"strongest": real.CAR_VALUES[top[0]]}


# Under- and overfitting

DEGREES = np.arange(1, 13)


def _few_cars() -> tuple[np.ndarray, ...]:
    """Return 25 cars to learn from, and all the others."""
    x, y = _cars_by_weight()
    order = np.random.default_rng(1).permutation(len(x))
    return x[order[:25]], y[order[:25]], x[order[25:]], y[order[25:]]


def _curve(degree: int) -> Any:
    from sklearn.linear_model import LinearRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import MinMaxScaler, PolynomialFeatures

    return make_pipeline(
        MinMaxScaler((-1, 1)), PolynomialFeatures(degree, include_bias=False), LinearRegression()
    )


def degree_errors(ax: Any) -> Facts:
    """Compare the error for known and for new cars."""
    from sklearn.metrics import root_mean_squared_error as error

    x, y, new_x, new_y = _few_cars()
    # The other cars may be lighter or heavier than the 25. A curve has no say outside of them.
    inside = (new_x[:, 0] >= x.min()) & (new_x[:, 0] <= x.max())
    known, new = [], []
    for degree in DEGREES:
        model = _curve(int(degree)).fit(x, y)
        known.append(error(y, model.predict(x)))
        new.append(error(new_y[inside], model.predict(new_x[inside])))
    ax.plot(DEGREES, known, "o-", color=GREY, lw=2, label="the 25 known cars")
    ax.plot(DEGREES, new, "o-", color=BLUE, lw=2, label=f"{inside.sum()} new cars")
    ax.set(xlabel="degree of the curve", ylabel="typical error (mpg)", xticks=DEGREES, ylim=(0, 12))
    ax.legend(loc="upper left")
    best = int(np.argmin(new))
    return {
        "best": int(DEGREES[best]),
        "error": new[best],
        "known_last": known[-1],
        "new_last": new[-1],
    }


def car_curve(degree: int) -> Draw:
    """Draw the curve of this degree through 25 cars."""

    def draw(ax: Any) -> Facts:
        x, y, new_x, new_y = _few_cars()
        ax.scatter(new_x, new_y, s=5, c="#c3c8d0", lw=0)
        line = np.linspace(x.min(), x.max(), 300)[:, None]
        ax.plot(line, _curve(degree).fit(x, y).predict(line), color="black", lw=2)
        ax.scatter(x, y, s=18, c=BLUE, zorder=3)
        ax.set(xlabel="weight (tonnes)", ylabel="mpg", ylim=(5, 48))
        return {"degree": degree}

    return draw


# Ridge


def ridge_path(ax: Any) -> Facts:
    """Draw the weights while the penalty grows."""
    from sklearn.linear_model import Ridge

    x, y = _diabetes()
    x = _standard(x)
    strength = np.logspace(-1, 5, 80)
    weights = np.array([Ridge(a).fit(x, y).coef_ for a in strength]).T
    strong = {"bmi": BLUE, "s5": ORANGE, "s1": GREEN}
    for name, row in zip(tp.DIABETES_NAMES, weights, strict=True):
        ax.plot(strength, row, lw=2, color=strong.get(name, "#c3c8d0"), zorder=2 + (name in strong))
        if name in strong:
            ax.plot([], [], lw=2, color=strong[name], label=tp.DIABETES_NAMES[name])
    ax.axhline(0, color="black", lw=0.6)
    ax.set(xscale="log", xlabel="strength of the penalty", ylabel="weight")
    ax.legend(loc="lower right")
    return {"zeros": int((weights == 0).sum()), "features": len(weights)}


def _few_patients(strengths: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Learn from 30 patients, 40 times, and return the mean error for all the others."""
    from sklearn.linear_model import LinearRegression, Ridge
    from sklearn.metrics import root_mean_squared_error as error

    x, y = _diabetes()
    rng = np.random.default_rng(0)
    plain, ridge = [], []
    for _ in range(40):
        order = rng.permutation(len(x))
        few, rest = order[:30], order[30:]
        plain.append(
            error(y[rest], _scaled(LinearRegression()).fit(x[few], y[few]).predict(x[rest]))
        )
        ridge.append([
            error(y[rest], _scaled(Ridge(a)).fit(x[few], y[few]).predict(x[rest])) for a in strengths
        ])  # fmt: skip
    return np.array(plain), np.array(ridge)


def ridge_error(ax: Any) -> Facts:
    """Show where the penalty helps."""
    strengths = np.logspace(-1, 4, 16)
    plain, ridge = _few_patients(strengths)
    ax.plot(strengths, ridge.mean(0), color=BLUE, lw=2, label="Ridge")
    ax.axhline(plain.mean(), color=GREY, ls="--", lw=1.5, label="no penalty")
    ax.set(xscale="log", xlabel="strength of the penalty", ylabel="typical error")
    ax.legend(loc="upper left")
    best = int(ridge.mean(0).argmin())
    return {"strength": float(strengths[best]), "ridge": float(ridge.mean(0)[best]),
            "plain": float(plain.mean())}  # fmt: skip


def ridge_weights(ax: Any) -> Facts:
    """Compare the weights of four linked blood fats."""
    from sklearn.linear_model import LinearRegression, Ridge

    x, y = _diabetes()
    x = _standard(x)
    columns = [4, 5, 6, 7]
    plain, ridge = LinearRegression().fit(x, y).coef_, Ridge(30).fit(x, y).coef_
    ax.bar(np.arange(4) - 0.19, plain[columns], 0.34, color=GREY, label="no penalty")
    ax.bar(np.arange(4) + 0.19, ridge[columns], 0.34, color=BLUE, label="Ridge, strength 30")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(range(4), ["cholesterol", "LDL", "HDL", "ratio"])
    ax.set(ylabel="weight")
    ax.legend(loc="lower right")
    return {
        "plain": float(np.abs(plain[columns]).max()),
        "ridge": float(np.abs(ridge[columns]).max()),
    }


# Elastic-Net


def net_path(ax: Any) -> Facts:
    """Follow two linked blood values for Lasso and for Elastic-Net."""
    from sklearn.linear_model import enet_path

    x, y = _diabetes()
    x = _standard(x)
    strength = np.logspace(1.3, -1, 100)
    both = {}
    for name, ratio, color in (("Lasso", 1.0, GREY), ("Elastic-Net", 0.5, GREEN)):
        _, weights, _ = enet_path(x, y - y.mean(), l1_ratio=ratio, alphas=strength, max_iter=20_000)
        for which, dash, value in ((6, "-", "HDL"), (7, "--", "cholesterol / HDL")):
            ax.plot(strength, weights[which], dash, color=color, lw=2, label=f"{name}: {value}")
        both[name] = float(((weights[6] != 0) & (weights[7] != 0)).mean())
    ax.axhline(0, color="black", lw=0.6)
    ax.set(xscale="log", xlabel="strength of the penalty", ylabel="weight", ylim=(None, 14))
    ax.legend(loc="upper right", ncols=2)
    return both


def net_mix(ax: Any) -> Facts:
    """Let cross-validation choose the mix."""
    from sklearn.linear_model import ElasticNetCV

    x, y = _diabetes()
    x = _standard(x)
    mixes = [0.05, 0.25, 0.5, 0.75, 1.0]
    error = []
    for mix in mixes:
        model = ElasticNetCV(
            l1_ratio=mix, alphas=np.logspace(-2, 1.5, 40), cv=_folds(), max_iter=20_000
        )
        error.append(float(np.sqrt(model.fit(x, y).mse_path_.mean(1).min())))
    ax.plot(mixes, error, "o-", color=BLUE, lw=2)
    ax.set(xlabel="share of the Lasso penalty", ylabel="lowest error")
    ax.ticklabel_format(axis="y", useOffset=False)
    return {
        "best": mixes[int(np.argmin(error))],
        "gap": max(error) - min(error),
        "error": min(error),
    }


# Bayesian regression


def belief(patients: int) -> Draw:
    """Fit the line to this many patients and show the doubt about it."""

    def draw(ax: Any) -> Facts:
        from sklearn.linear_model import BayesianRidge

        x, y = _diabetes("bmi")
        x, y = x[:patients], y[:patients]
        model = BayesianRidge().fit(x, y)
        line = np.linspace(17, 43, 100)[:, None]
        mean, std = model.predict(line, return_std=True)
        std = np.sqrt(std**2 - 1 / model.alpha_)  # only the doubt about the line
        ax.fill_between(line[:, 0], mean - 2 * std, mean + 2 * std, color=LIGHT[0], lw=0)
        ax.plot(line[:, 0], mean, color="black", lw=2)
        ax.scatter(x, y, s=12 if patients < 100 else 4, c=BLUE, alpha=0.7, lw=0, zorder=3)
        ax.set(xlabel="body mass index", ylabel="progression", ylim=(0, 400))
        return {"patients": len(x), "doubt": float(2 * std[len(std) // 2]), "edge": float(2 * std[-1]),
                "slope": float(model.coef_[0])}  # fmt: skip

    return draw


# Isotonic regression


def _power() -> tuple[np.ndarray, np.ndarray]:
    """Return horsepower and miles per gallon of each car, sorted by horsepower."""
    x, y, _ = real.cars()
    power = x[:, real.CAR_VALUES.index("horsepower")]
    order = np.argsort(power, kind="stable")
    return power[order], y[order]


def falling_line(count: int | None) -> Draw:
    """Fit all cars, or only this many, spread over the whole range."""

    def draw(ax: Any) -> Facts:
        from sklearn.isotonic import IsotonicRegression

        x, y = _power()
        if count:
            some = np.linspace(0, len(x) - 1, count).round().astype(int)
            x, y = x[some], y[some]
        fitted = IsotonicRegression(increasing=False).fit_transform(x, y)
        ax.scatter(x, y, s=16 if count else 9, c=BLUE, alpha=0.5, lw=0)
        ax.plot(x, fitted, color="black", lw=2)
        ax.set(xlabel="horsepower", ylabel="miles per gallon")
        steps = np.diff(fitted)
        return {
            "largest_step": float(steps.max()), "level": int((steps == 0).sum()), "steps": len(steps),
            "levels": len(np.unique(fitted)), "data_goes_up": bool((np.diff(y) > 0).any()),
        }  # fmt: skip

    return draw


def falling_scores(ax: Any) -> Facts:
    """Compare with a straight line and with a model that may go anywhere."""
    from sklearn.isotonic import IsotonicRegression
    from sklearn.linear_model import LinearRegression
    from sklearn.neighbors import KNeighborsRegressor

    x, y = _power()
    x = x[:, None]
    scores = {
        "straight line": _score(LinearRegression(), x, y),
        "only goes down": _score(IsotonicRegression(increasing=False, out_of_bounds="clip"), x, y),
        "1 neighbor, goes anywhere": _score(KNeighborsRegressor(1), x, y),
    }
    _bars(ax, list(scores), np.array(list(scores.values())))
    return {"score": scores["only goes down"], "line": scores["straight line"]}


# Probability calibration


@lru_cache
def _eights() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return which digit is an 8, and what the model says before and after the repair."""
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.naive_bayes import GaussianNB

    x, target = real.digits()
    y = (target == 8).astype(int)
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    plain = GaussianNB(var_smoothing=1e-2)
    before, after = (
        cross_val_predict(m, x, y, cv=folds, method="predict_proba")[:, 1]
        for m in (plain, CalibratedClassifierCV(plain, method="isotonic"))
    )
    return y, before, after


def spoken(after: bool) -> Draw:
    """Count how often the model says each probability."""

    def draw(ax: Any) -> Facts:
        y, *both = _eights()
        said = both[after]
        bins = np.linspace(0, 1, 11)
        counts = [np.histogram(said[y == group], bins)[0] for group in (1, 0)]
        ax.bar(bins[:-1] + 0.05, counts[0], 0.085, color=BLUE, label="an 8")
        ax.bar(
            bins[:-1] + 0.05,
            counts[1],
            0.085,
            bottom=counts[0],
            color="#c3c8d0",
            label="another digit",
        )
        ax.set(xlabel="the model says: it is an 8", ylabel="digits", yscale="symlog")
        ax.set_yticks([0, 10, 100, 1000], ["0", "10", "100", "1000"])
        ax.legend(loc="upper center")
        alarms = int(((said >= 0.9) & (y == 0)).sum())
        return {"sure": int((said >= 0.9).sum()), "alarms": alarms}

    return draw


# Stochastic gradient descent


def _walk(step: float, passes: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """Return the error after each patient, and the lowest error that is possible."""
    from sklearn.linear_model import SGDRegressor

    x, y = _diabetes()
    x, y = _standard(x), _standard(y)
    best = np.linalg.lstsq(x, y, rcond=None)[0]
    model = SGDRegressor(penalty=None, fit_intercept=False, learning_rate="constant", eta0=step)
    errors = [1.0]
    rng = np.random.default_rng(0)
    for _ in range(passes):
        for patient in rng.permutation(len(x)):
            model.partial_fit(x[[patient]], y[[patient]])
            errors.append(float(((x @ model.coef_ - y) ** 2).mean()))
    return np.array(errors), float(((x @ best - y) ** 2).mean())


def descent(step: float) -> Draw:
    """Draw the error while SGD walks with this step size."""

    def draw(ax: Any) -> Facts:
        errors, best = _walk(step, 3)
        ax.plot(errors, color=BLUE, lw=1.2)
        ax.axhline(best, color=GREEN, ls="--", lw=1.5)
        ax.set(xlabel="steps", ylabel="error", ylim=(0.4, 1.3))
        return {
            "step": step,
            "end": float(errors[-100:].mean()),
            "best": best,
            "worst": float(errors.max()),
        }

    return draw


# Generalized linear models


def _rainy_months() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return for 48 months: the mean warmest temperature, the number of rainy days, the month."""
    days = real.weather()
    months = days["date"].astype("datetime64[M]")
    each = np.unique(months)
    warm = np.array([days["high"][months == m].mean() for m in each])
    rainy = np.array([(days["rain"][months == m] > 0).sum() for m in each])
    return warm[:, None], rainy, each.astype(int) % 12


def rain_curve(ax: Any) -> Facts:
    """Compare a Poisson curve with a straight line for counts."""
    from sklearn.linear_model import LinearRegression, PoissonRegressor

    x, y, _ = _rainy_months()
    line = np.linspace(x.min() - 2, 36, 200)[:, None]
    middle = x.mean()
    curve = PoissonRegressor(alpha=0).fit(x - middle, y).predict(line - middle)
    straight = LinearRegression().fit(x, y).predict(line)
    ax.scatter(x, y, s=22, c=BLUE, zorder=3, label="a month")
    ax.plot(line, curve, color="black", lw=2, label="Poisson model")
    ax.plot(line, straight, color=ORANGE, lw=2, ls="--", label="straight line")
    ax.axhline(0, color="black", lw=0.6)
    ax.set(xlabel="mean of the warmest temperatures (°C)", ylabel="days with rain")
    ax.legend(loc="upper right")
    return {"months": len(x), "curve_low": float(curve.min()), "line_low": float(straight.min()),
            "ten": float(np.interp(10, line[:, 0], curve)),
            "twenty_five": float(np.interp(25, line[:, 0], curve))}  # fmt: skip


def rain_by_month(ax: Any) -> Facts:
    """Show the mean number of rainy days in each calendar month."""
    _, y, month = _rainy_months()
    means = np.array([y[month == m].mean() for m in range(12)])
    ax.bar(range(12), means, 0.7, color=BLUE)
    ax.set_xticks(range(12), list("JFMAMJJASOND"))
    ax.set(ylabel="days with rain")
    return {"most": float(means.max()), "least": float(means.min())}


def rain_chances(ax: Any) -> Facts:
    """Show how likely each count is in a cold and in a warm month."""
    from scipy.stats import poisson
    from sklearn.linear_model import PoissonRegressor

    x, y, _ = _rainy_months()
    middle = x.mean()
    model = PoissonRegressor(alpha=0).fit(x - middle, y)
    days = np.arange(0, 32)
    for degrees, color in ((10, BLUE), (25, ORANGE)):
        mean = model.predict([[degrees - middle]])[0]
        ax.plot(
            days,
            100 * poisson.pmf(days, mean),
            "o-",
            ms=3,
            color=color,
            lw=1.5,
            label=f"{degrees} °C",
        )
    ax.set(xlabel="days with rain in a month", ylabel="chance (%)")
    ax.legend(loc="upper right")
    return {}


# Cross decomposition


def two_tables(body: bool) -> Draw:
    """Show how much each value counts in the direction that CCA found."""

    def draw(ax: Any) -> Facts:
        from sklearn.cross_decomposition import CCA
        from sklearn.datasets import load_linnerud

        data = load_linnerud()
        model = CCA(n_components=1).fit(data.target, data.data)
        weights = (model.x_weights_ if body else model.y_weights_)[:, 0]
        names = ["weight", "waist", "pulse"] if body else ["chin-ups", "sit-ups", "jumps"]
        order = np.argsort(np.abs(weights))[::-1]
        _bars(ax, [names[i] for i in order], weights[order], "{:+.2f}")
        return {"first": names[order[0]]}

    return draw


LINES: dict[str, Topic] = {
    "linear-regression": Topic(
        "Linear Regression",
        "Find the straight line with the smallest squared errors.",
        "Real case: how far does this car go with one gallon?",
        ("Solution", r"$\hat{y}=w^\top x+b\qquad \min_{w,b}\ \sum_i\,(y_i-w^\top x_i-b)^2$"),
        (Plot("Heavy cars need more fuel", car_line),
         Plot("What is left over", car_errors, "a bend: the line is too simple"),
         Plot("Guesses with six values", car_guesses, lambda f: f"off by {f['error']:.1f} miles, new cars"),
         Plot("The strongest values", car_weights, "after scaling, in miles per gallon")),
        lambda f: ((f"{f[0]['per_100_kg']:.1f}".replace("-", "−"), "miles per gallon for each 100 kg"),
                   (f"{f[0]['score']:.2f}", "R² with the weight alone"),
                   (f"{f[2]['score']:.2f}", "R² with six values")),
        ("The effect of each value is a straight line.", "The errors have a similar size everywhere."),
        ("Always draw the errors.", "Scale before you compare weights.",
         "Use it first, then try complex models."),
        ("One wild point can pull the line.", "A link is not a cause."),
        real.CARS, "auto_examples/linear_model/plot_ols_ridge.html",
    ),
    "overfitting": Topic(
        "Underfitting and Overfitting",
        "Too simple misses the pattern. Too flexible learns the noise.",
        "Real case: how far does a car go with one gallon, learned from 25 cars?",
        ("Error", r"$E\,[(y-\hat{f}(x))^2]=\mathrm{bias}^2+\mathrm{variance}+\mathrm{noise}$"),
        (Plot("The error for new cars tells the truth", degree_errors),
         Plot("Degree 1: one line", car_curve(1), "grey: cars it has not seen"),
         Plot("Degree 2: a soft bend", car_curve(2), "grey: cars it has not seen"),
         Plot("Degree 12: wild", car_curve(12), "grey: cars it has not seen")),
        lambda f: ((f"{f[0]['best']}", "best degree for new cars"),
                   (f"{f[0]['known_last']:.1f}", "error at degree 12, known cars"),
                   (f"{f[0]['new_last']:.1f}", "error at degree 12, new cars")),
        ("New data look like the known data.",),
        ("Judge only with data that the model has not seen.", "More data allow a more flexible model.",
         "A penalty calms a flexible model."),
        ("A low error for known data proves nothing.", "Curves go wild at the edges."),
        real.CARS, "auto_examples/model_selection/plot_underfitting_overfitting.html",
    ),
    "ridge": Topic(
        "Ridge Regression",
        "Fit a line, but keep all weights small. It helps when you have little data.",
        "Real case: how far will diabetes go, learned from only 30 patients?",
        ("Goal", r"$\min_w\ \|y-Xw\|_2^2+\alpha\,\|w\|_2^2$"),
        (Plot("Weights shrink, but never become zero", ridge_path),
         Plot("With 30 patients the penalty helps", ridge_error,
              lambda f: f"error {f['plain']:.0f} without, {f['ridge']:.0f} with the best penalty"),
         Plot("Linked values calm down", ridge_weights, "all 442 patients")),
        lambda f: ((f"{f[0]['zeros']}", "of the weights become exactly zero"),
                   (f"{f[1]['plain'] - f[1]['ridge']:.0f}", "points less error with 30 patients"),
                   (f"{f[2]['plain']:.0f} to {f[2]['ridge']:.0f}", "size of the largest blood fat weight")),
        ("Most features matter a little.", "The effect of each feature is a straight line."),
        ("Scale the features first.", "Let RidgeCV choose the strength.",
         "Want fewer features? Use Lasso."),
        ("Too much penalty hides real effects.", "It keeps every feature."),
        PATIENTS, "auto_examples/linear_model/plot_ridge_path.html",
    ),
    "elastic-net": Topic(
        "Elastic-Net",
        "Mix the penalties of Lasso and Ridge. Linked features stay together.",
        "Real case: which blood values tell how far diabetes will go?",
        ("Goal", r"$\min_w\ \frac{1}{2n}\|y-Xw\|_2^2+\alpha\rho\,\|w\|_1+\frac{\alpha(1-\rho)}{2}\|w\|_2^2$"),
        (Plot("Two linked blood values, two models", net_path),
         Plot("At strength 1", tp.elastic_net, "Lasso drops one of the two, Elastic-Net keeps both"),
         Plot("Which mix is best?", net_mix, lambda f: f"all mixes lie within {f['gap']:.2f} points")),
        lambda f: ((f"{f[1]['correlation']:+.2f}".replace("-", "−"), "link between the two blood values"),
                   (f"{f[0]['Lasso']:.0%}", "of the path: Lasso uses both"),
                   (f"{f[0]['Elastic-Net']:.0%}", "of the path: Elastic-Net uses both")),
        ("Some features come in linked groups.", "The effect of each feature is a straight line."),
        ("Scale the features first.", "ElasticNetCV finds the mix and the strength."),
        ("Two settings to tune instead of one.", "A kept feature is not proven to be a cause."),
        PATIENTS, "auto_examples/linear_model/plot_lasso_lasso_lars_elasticnet_path.html",
    ),
    "bayesian-regression": Topic(
        "Bayesian Regression",
        "A line with a band for the doubt. With few data it stays careful, so the line is flat.",
        "Real case: how far does diabetes go at each body mass index?",
        ("Bayes", r"$p(w\mid X,y)\ \propto\ p(y\mid X,w)\;p(w)$"),
        (Plot("After 20 patients", belief(20)),
         Plot("After 10 patients", belief(10), lambda f: f"slope {f['slope']:.1f}"),
         Plot("After 80 patients", belief(80), lambda f: f"slope {f['slope']:.1f}"),
         Plot("After all patients", belief(442), lambda f: f"slope {f['slope']:.1f}")),
        lambda f: ((f"± {f[1]['doubt']:.0f}", "doubt after 10 patients"),
                   (f"± {f[3]['doubt']:.0f}", f"doubt after {f[3]['patients']} patients"),
                   (f"{f[3]['slope']:.1f}", "points more for each BMI point")),
        ("The effect is a straight line.", "The errors follow a bell curve."),
        ("Ask for the doubt: return_std=True.", "Good for small data.",
         "The penalty is chosen for you."),
        ("The band is about the line, not about one patient.",
         "A wrong shape stays wrong, also with a small band."),
        PATIENTS, "auto_examples/linear_model/plot_bayesian_ridge_curvefit.html",
    ),
    "isotonic-regression": Topic(
        "Isotonic Regression",
        "The line may only go one way. Here it stays level or goes down, but never up.",
        "Real case: does more horsepower always mean fewer miles?",
        ("Goal", r"$\min\ \sum_i\,(y_i-\hat{y}_i)^2\quad\mathrm{with}\quad"
                 r"\hat{y}_i\geq\hat{y}_j\ \ \mathrm{if}\ \ x_i\leq x_j$"),
        (Plot("All 392 cars", falling_line(None)),
         Plot("Only 20 cars", falling_line(20), lambda f: f"{f['levels']} levels"),
         Plot("How good are the guesses?", falling_scores, "R² for new cars")),
        lambda f: ((f"{f[0]['level']} of {f[0]['steps']}", "steps stay level"),
                   (f"{f[2]['line']:.2f}", "R² of a straight line, new cars"),
                   (f"{f[2]['score']:.2f}", "R² of this model, new cars")),
        ("More power never means more miles.",),
        ("Use it if you know the direction, not the shape.", "It repairs probabilities of other models.",
         "For a rising line: increasing=True."),
        ("Only one feature.", "With little data it makes big jumps."),
        "392 cars from 1970 to 1982", "auto_examples/miscellaneous/plot_isotonic_regression.html",
    ),
    "probability-calibration": Topic(
        "Probability Calibration",
        "If a model says 80 percent, it should be right 8 times out of 10.",
        "Real case: is this handwritten digit an 8?",
        ("Goal", r"$P(y=1\mid \hat{p}=p)=p$"),
        (Plot("What the model says, and what is true", tp.probability_calibration),
         Plot("Before", spoken(after=False),
              lambda f: f"{f['alarms']} of {f['sure']} sure answers are wrong"),
         Plot("After", spoken(after=True),
              lambda f: f"{f['alarms']} of {f['sure']} sure answers are wrong")),
        lambda f: ((f"{f[0]['before']:.3f}", "Brier score before, 0 is perfect"),
                   (f"{f[0]['after']:.3f}", "Brier score after"),
                   (f"{f[1]['alarms']} to {f[2]['alarms']}", "wrong answers with 90% or more")),
        ("New data look like the known data.",),
        ("Draw the curve before you trust a probability.", "Much data: isotonic. Little data: sigmoid.",
         "Repair with new data."),
        ("It repairs the probability, not a bad model.", "Few cases in a bin give a shaky curve."),
        DIGITS, "auto_examples/calibration/plot_calibration_curve.html",
    ),
    "stochastic-gradient-descent": Topic(
        "Stochastic Gradient Descent",
        "Look at one example, take a small step downhill, repeat.",
        "Real case: can a model learn from diabetes patients one by one?",
        ("Step", r"$w\ \leftarrow\ w-\eta\,\nabla_w\,L(w;\,x_i,y_i)$"),
        (Plot("Each step uses one patient", tp.stochastic_gradient_descent),
         Plot("Small steps: slow", descent(0.0003), "step 0.0003, green: the best error"),
         Plot("Good steps", descent(0.005), "step 0.005, green: the best error"),
         Plot("Large steps: restless", descent(0.05), "step 0.05, green: the best error")),
        lambda f: ((f"{f[1]['end']:.2f}", "error at the end, small steps"),
                   (f"{f[2]['end']:.2f}", "error at the end, good steps"),
                   (f"{f[3]['end']:.2f}", "error at the end, large steps")),
        ("The order of the examples is random.",),
        ("Scale the features first.", "Make the steps smaller over time.",
         "partial_fit learns from data that do not fit into memory."),
        ("A large step can jump away for ever.", "It needs more tuning than a direct solution."),
        PATIENTS, "auto_examples/linear_model/plot_sgd_early_stopping.html",
    ),
    "generalized-linear-models": Topic(
        "Generalized Linear Models",
        "Some targets are counts. A count is never below zero, and the model knows it.",
        "Real case: how many days does it rain in a month in Seattle?",
        ("Poisson", r"$\log E[y\mid x]=w^\top x+b\qquad y\in\{0,1,2,\dots\}$"),
        (Plot("Warm months have fewer days with rain", rain_curve),
         Plot("Through the year", rain_by_month,
              lambda f: f"from {f['least']:.0f} to {f['most']:.0f} days"),
         Plot("How likely is each count?", rain_chances, "by the Poisson model")),
        lambda f: ((f"{f[0]['ten']:.0f} days", "with rain in a month with 10 °C"),
                   (f"{f[0]['twenty_five']:.0f} days", "with rain in a month with 25 °C"),
                   (f"{f[0]['line_low']:.0f} days".replace("-", "−"), "where the straight line ends")),
        ("Effects multiply instead of add.", "Poisson: the spread grows with the mean."),
        ("Counts: PoissonRegressor.", "Costs and amounts: GammaRegressor.",
         "Both in one: TweedieRegressor."),
        ("Counts with a much larger spread need another model.", "Here no month can have more than 31 days."),
        real.WEATHER, "auto_examples/linear_model/plot_poisson_regression_non_normal_loss.html",
    ),
    "cross-decomposition": Topic(
        "Cross Decomposition",
        "Two tables about the same people. Find what connects them.",
        "Real case: does the body tell how well a man does in the gym?",
        ("CCA", r"$\max_{u,v}\ \mathrm{corr}(Xu,\,Yv)$"),
        (Plot("One number for the body, one for the sport", tp.cross_decomposition),
         Plot("The body", two_tables(body=True), lambda f: f"{f['first']} counts most"),
         Plot("The sport", two_tables(body=False), lambda f: f"{f['first']} count most")),
        lambda f: ((f"{f[0]['together']:.2f}", "link of the two mixed numbers"),
                   (f"{f[0]['best_single']:.2f}", "best link of two single values"),
                   ("20 men", "only, so read it with care")),
        ("The link is a straight line.", "Both tables have the same rows."),
        ("Scale is done for you.", "Many linked features: use PLSRegression."),
        ("With few rows it finds links by chance.", "Check the link with new data."),
        MEN, "auto_examples/cross_decomposition/plot_compare_cross_decomposition.html",
    ),
}  # fmt: skip
