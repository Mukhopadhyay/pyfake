from datetime import datetime, timedelta
from typing import Any, Literal, TypedDict

import numpy as np
from numpy.typing import NDArray

trend_literals = Literal["upward", "downward", "flat"]


class TrendDict(TypedDict):
    type: trend_literals
    slope: float


freq_literals = Literal["minute", "hour", "day", "week", "month"]

# Number of periods in one seasonal cycle for each seasonality type
SEASON_PERIODS = {
    "minute": 60,
    "hour": 24,
    "day": 7,
    "week": 52,
    "month": 12,
}


class SeasonalityDict(TypedDict):
    type: freq_literals
    amplitude: float


class NoiseDict(TypedDict):
    distribution: Literal["normal", "uniform"]
    mean: float
    std: float


class AnomalyDict(TypedDict):
    count: int | None
    percentage: float | None
    # Either count or percentage must be provided, but not both
    # count will take precedence if both are provided
    magnitude: float
    type: Literal["spike", "dip", "shift", "outlier", "seasonal_anomaly"]
    # Only applies to "seasonal_anomaly": the cycle length of the injected wave.
    # Defaults to the series frequency.
    seasonality: freq_literals | None


class Timeseries:
    """
    Generates a synthetic time series: a baseline and a linear trend, with optional
    noise, seasonality, anomalies and missing values.

    Args:
        start: When the series starts, as a `datetime` or an ISO 8601 string.
        periods: How many points to generate.
        freq: The spacing between points: `"minute"`, `"hour"`, `"day"`, `"week"` or
            `"month"`. A month is a fixed 30 days.
        trend: `"upward"`, `"downward"` or `"flat"` for a slope of 0.1, -0.1 or 0 per
            period, or a dict with `type` and `slope`.
        baseline: The value the trend starts from.
        seed: Makes the noise, anomalies and missing values reproducible.
        noise: The standard deviation of Gaussian noise, or a dict with `distribution`
            (`"normal"` or `"uniform"`), `mean` and `std`. Uniform noise lies between
            `mean - std` and `mean + std`.
        seasonality: One or more sine waves. Each is the name of a cycle length, or a
            dict with `type` and `amplitude`.
        anomalies: A dict with `type`, `magnitude`, and either `count` or `percentage`.
        missing: The probability that a value is replaced by NaN.
        min_value: Raise lower values to this one.
        max_value: Lower higher values to this one.
    """

    def __init__(
        self,
        start: datetime | str,
        periods: int,
        freq: freq_literals,
        trend: trend_literals | TrendDict | None = "upward",
        baseline: float = 100.0,
        seed: int | None = None,
        noise: float | NoiseDict | None = None,
        seasonality: freq_literals
        | SeasonalityDict
        | list[freq_literals | SeasonalityDict]
        | None = None,
        anomalies: AnomalyDict | None = None,
        missing: float | None = None,
        min_value: float | None = None,
        max_value: float | None = None,
        # end: Optional[datetime | str] = None,
    ):
        if isinstance(start, str):
            start = datetime.fromisoformat(start)
        self.start = start
        self.periods = periods
        self.freq = freq
        self.baseline = baseline
        self.seed = seed

        if trend is None:
            trend = "upward"

        self.trend = trend
        self.noise = noise
        self.seasonality = seasonality
        self.anomalies = anomalies
        self.missing = missing

        self.min_value = min_value
        self.max_value = max_value

        # self.end = end

        self._set_seed()

    def _generate_time_index(self) -> list[datetime]:
        delta_map = {
            "minute": timedelta(minutes=1),
            "hour": timedelta(hours=1),
            "day": timedelta(days=1),
            "week": timedelta(weeks=1),
            "month": timedelta(days=30),
        }
        delta = delta_map[self.freq]
        return [self.start + i * delta for i in range(self.periods)]

    def _generate_baseline(self) -> NDArray[np.float64]:
        """
        Generates the baseline values for the time series based on the provided baseline parameter.
        """
        return np.full(self.periods, self.baseline, dtype=float)

    def _apply_trend(self, y: NDArray[np.float64]) -> NDArray[np.float64]:

        t = np.arange(self.periods)

        slope: float
        if isinstance(self.trend, str):
            slope = {"upward": 0.1, "downward": -0.1, "flat": 0}[self.trend]
        else:
            base = self.trend["slope"]
            if self.trend["type"] == "downward":
                slope = -abs(base)
            elif self.trend["type"] == "upward":
                slope = abs(base)
            else:
                slope = 0

        result: NDArray[np.float64] = y + slope * t
        return result

    def _apply_noise(self, y: NDArray[np.float64]) -> NDArray[np.float64]:
        if not self.noise:
            return y

        if isinstance(self.noise, (int, float)):
            # Generate simple Gaussian noise if noise is provided
            # as a single number (std deviation)
            scale = self.noise
            noise = self._rng.normal(0, scale=scale, size=self.periods)

        else:
            if self.noise["distribution"] == "normal":
                noise = self._rng.normal(
                    loc=self.noise.get("mean", 0),
                    scale=self.noise.get("std", 1),
                    size=self.periods,
                )
            else:
                std = self.noise.get("std", 1)
                mean = self.noise.get("mean", 0)
                noise = self._rng.uniform(
                    low=mean - std,
                    high=mean + std,
                    size=self.periods,
                )

        return y + noise

    def _apply_seasonality(self, y: NDArray[np.float64]) -> NDArray[np.float64]:
        if not self.seasonality:
            return y

        seasonality = self.seasonality
        if not isinstance(seasonality, list):
            seasonality = [seasonality]

        t = np.arange(self.periods)

        for s in seasonality:
            if isinstance(s, str):
                period = SEASON_PERIODS[s]
                amplitude: float = 10
            else:
                period = SEASON_PERIODS[s["type"]]
                amplitude = s["amplitude"]

            y += amplitude * np.sin(2 * np.pi * t / period)

        return y

    def _inject_anomalies(self, y: NDArray[np.float64]) -> NDArray[np.float64]:
        if not self.anomalies:
            return y
        count = self.anomalies.get("count")
        if not count:
            percentage = self.anomalies.get("percentage") or 0
            count = int(self.periods * percentage)

        idx = np.sort(self._rng.choice(self.periods, count, replace=False))
        magnitude = self.anomalies["magnitude"]
        anomaly_type = self.anomalies["type"]

        if anomaly_type == "spike":
            y[idx] *= 1 + magnitude
        elif anomaly_type == "dip":
            y[idx] *= 1 - magnitude
        elif anomaly_type == "shift":
            # Each anomaly is a level shift: every value from that point on moves by magnitude
            for i in idx:
                y[i:] += magnitude
        elif anomaly_type == "outlier":
            y[idx] = y[idx] + self._rng.normal(0, magnitude * 10, size=count)
        elif anomaly_type == "seasonal_anomaly":
            # Each anomaly adds one full cycle of a sine wave with amplitude magnitude,
            # a burst of seasonality that the rest of the series doesn't have
            period = SEASON_PERIODS[self.anomalies.get("seasonality") or self.freq]
            for i in idx:
                cycle = np.arange(min(period, self.periods - i))
                y[i : i + len(cycle)] += magnitude * np.sin(2 * np.pi * cycle / period)
        else:
            raise ValueError(f"Unknown anomaly type: {anomaly_type!r}")

        return y

    def _inject_missing(self, y: NDArray[np.float64]) -> NDArray[np.float64]:
        if not self.missing:
            return y

        prob = self.missing

        missing_idx = self._rng.random(self.periods) < prob
        y[missing_idx] = np.nan
        return y

    def _apply_constraints(self, y: NDArray[np.float64]) -> NDArray[np.float64]:
        if self.min_value is not None:
            y = np.maximum(y, self.min_value)
        if self.max_value is not None:
            y = np.minimum(y, self.max_value)
        return y

    def _set_seed(self) -> None:
        # A private generator, so seeding never touches numpy's global random state.
        # It restarts on every generate() call, so the same seed gives the same series.
        self._rng = np.random.default_rng(self.seed)

    def _format_output(
        self, t: list[datetime], y: NDArray[np.float64]
    ) -> list[tuple[datetime, Any]]:
        return list(zip(t, y))

    def generate(self) -> list[tuple[datetime, Any]]:
        """
        Generate the series.

        With a seed, every call returns the same series.

        Returns:
            One `(datetime, value)` pair per period, in chronological order. The values
            are NumPy floats.

        Raises:
            ValueError: If the anomaly `type` is unknown, or if there are more anomalies
                than periods.
        """
        self._set_seed()
        t = self._generate_time_index()
        y = self._generate_baseline()
        y = self._apply_trend(y)
        y = self._apply_noise(y)
        y = self._apply_seasonality(y)
        y = self._inject_anomalies(y)
        y = self._inject_missing(y)
        y = self._apply_constraints(y)

        return self._format_output(t, y)
