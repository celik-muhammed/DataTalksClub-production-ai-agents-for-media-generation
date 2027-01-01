"""Load the real measurements that the posters use. Nothing is downloaded and nothing is invented.

Notes
-----
For users: most data comes with scikit-learn. The cars, the weather and the airports come with the
small package `vega_datasets`, so run the posters with ``--with "vega_datasets>=0.9,<1"``.

For developers: each function returns plain arrays and reads its file only once. Do not change the
arrays that you get, because the next plot receives the same ones.

References
----------
scikit-learn data: https://scikit-learn.org/stable/datasets/toy_dataset.html
vega_datasets: https://github.com/altair-viz/vega_datasets
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

CARS = "398 cars from 1970 to 1982"
WEATHER = "1461 days in Seattle, 2012 to 2015"
JOBS = "jobs in 15 industries of the United States, 2006 to 2015"
FIELDS = "120 harvests of barley in Minnesota, 1931 and 1932"
STOCKS = "560 monthly prices of 5 stocks, 2000 to 2010"
AIRPORTS = "3069 airports of the United States, without Alaska and the islands"
CHINA = "a photo by danielbuechele, CC BY 2.0"
FLOWER = "a photo by vultilion, CC BY 2.0"
ORIGINS = ("USA", "Europe", "Japan")
CAR_VALUES = ("cylinders", "engine size", "horsepower", "weight", "acceleration", "year")


def _table(name: str) -> Any:
    try:
        from vega_datasets import local_data
    except ModuleNotFoundError as error:
        raise ModuleNotFoundError(
            'The package vega_datasets is missing. Add --with "vega_datasets>=0.9,<1" to uv run.'
        ) from error
    return getattr(local_data, name)()


@lru_cache
def cars(complete: bool = True) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Return six values of each car, its miles per gallon, and its name.

    Six cars have no horsepower in the data. `complete` leaves them out.
    """
    table = _table("cars")
    table = table[table.Miles_per_Gallon.notna()]
    if complete:
        table = table[table.Horsepower.notna()]
    x = np.c_[
        table.Cylinders, table.Displacement * 0.0163871, table.Horsepower,
        table.Weight_in_lbs * 0.45359237, table.Acceleration, table.Year.dt.year,
    ].astype(float)  # fmt: skip
    return x, table.Miles_per_Gallon.to_numpy(float), table.Name.tolist()


@lru_cache
def car_origins() -> np.ndarray:
    """Return where each car of `cars` comes from, as a place in `ORIGINS`."""
    table = _table("cars")
    table = table[table.Miles_per_Gallon.notna() & table.Horsepower.notna()]
    return np.array([ORIGINS.index(name) for name in table.Origin])


@lru_cache
def industries() -> tuple[np.ndarray, list[str], np.ndarray]:
    """Return the months, the industries, and the jobs (in thousands) with one column for each.

    Only industries without a part that is listed on its own, so no job counts twice.
    """
    names = (
        "mining_and_logging", "construction", "durable_goods", "nondurable_goods", "wholesale_trade",
        "retail_trade", "transportation_and_warehousing", "utilities", "information",
        "financial_activities", "professional_and_business_services",
        "education_and_health_services", "leisure_and_hospitality", "other_services", "government",
    )  # fmt: skip
    short = {
        "transportation_and_warehousing": "transport", "financial_activities": "finance",
        "professional_and_business_services": "business services",
        "education_and_health_services": "education and health",
        "leisure_and_hospitality": "hotels and leisure", "mining_and_logging": "mining",
        "durable_goods": "factories, durable", "nondurable_goods": "factories, other",
    }  # fmt: skip
    table = _table("us_employment")
    words = [short.get(n, n).replace("_", " ") for n in names]
    return table.month.to_numpy("datetime64[M]"), words, table[list(names)].to_numpy(float)


@lru_cache
def fields() -> tuple[np.ndarray, np.ndarray]:
    """Return which variety, place and year each harvest has (as zeros and ones), and its size.

    The rows come in a fixed random order, because the file is sorted.
    """
    table = _table("barley").sample(frac=1, random_state=0)
    x = np.column_stack(
        [table[c] == v for c in ("variety", "site", "year") for v in sorted(table[c].unique())]
    )
    return x.astype(float), table["yield"].to_numpy(float)


@lru_cache
def stock_prices() -> np.ndarray:
    """Return the monthly prices of Apple, Amazon, Google, IBM and Microsoft in dollars."""
    return _table("stocks").price.to_numpy(float)


@lru_cache
def rain_tomorrow() -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[str, ...]]:
    """Return what is known today, if it rains tomorrow, the date of tomorrow, and the names."""
    days = weather()
    rain, high, low, wind, date = (days[k] for k in ("rain", "high", "low", "wind", "date"))
    now = np.arange(2, len(rain) - 1)
    values = {
        "Rain today": rain[now],
        "Rain of three days": rain[now] + rain[now - 1] + rain[now - 2],
        "Day minus night": high[now] - low[now],
        "Warmest today": high[now],
        "Rain yesterday": rain[now - 1],
        "Coldest today": low[now],
        "Wind today": wind[now],
        "Warmer than yesterday": high[now] - high[now - 1],
        "More wind than yesterday": wind[now] - wind[now - 1],
    }
    return np.column_stack(list(values.values())), rain[now + 1] > 0, date[now + 1], tuple(values)


@lru_cache
def weather() -> dict[str, np.ndarray]:
    """Return the days: date, rain (mm), warmest and coldest temperature, wind, and the word."""
    table = _table("seattle_weather")
    return {
        "date": table.date.to_numpy("datetime64[D]"),
        "rain": table.precipitation.to_numpy(float),
        "high": table.temp_max.to_numpy(float),
        "low": table.temp_min.to_numpy(float),
        "wind": table.wind.to_numpy(float),
        "word": table.weather.to_numpy(str),
    }


@lru_cache
def airports() -> np.ndarray:
    """Return latitude and longitude of the airports between Canada and Mexico."""
    table = _table("airports")
    places = table[["latitude", "longitude"]].to_numpy(float)
    north, east = places.T
    return places[(north > 24) & (north < 50) & (east > -125) & (east < -66)]


@lru_cache
def digits() -> tuple[np.ndarray, np.ndarray]:
    """Return 1797 handwritten digits as 64 gray values, and what they are."""
    from sklearn.datasets import load_digits

    data = load_digits()
    return data.data, data.target


@lru_cache
def photo(name: str, step: int = 2) -> np.ndarray:
    """Return a photo that comes with scikit-learn. Each `step`-th pixel is used."""
    from sklearn.datasets import load_sample_image

    return load_sample_image(name)[::step, ::step] / 255
