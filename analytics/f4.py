"""F4 prediction outcomes and accuracy, evaluated on a single observation record."""

from functools import cache

import pandas as pd
from pydantic import BaseModel, ConfigDict

from emtra_common.bands import BandsConfig, band_group, horizon_band
from emtra_common.config import CONFIG_DIR, load_model

KEY = ["stop_id", "line_id", "bus_id"]
CELL = ["service_day", "line_id", "band_group", "horizon_band"]


class F4Config(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pairing_grace_s: int
    tolerance_s: dict[str, tuple[int, int]]


@cache
def _config() -> F4Config:
    return load_model(CONFIG_DIR / "f4.yaml", F4Config)


@cache
def band_config() -> BandsConfig:
    return load_model(CONFIG_DIR / "bands.yaml", BandsConfig)


def prediction_horizon(tau_s: float) -> str | None:
    """F4 and F12 include the upper limit of the final horizon band."""
    _, last_upper, last_label = band_config().horizon_bands[-1]
    return last_label if tau_s == last_upper else horizon_band(tau_s)


def estimate_outcomes(estimates_df: pd.DataFrame, arrivals_df: pd.DataFrame) -> pd.DataFrame:
    """Find the first arrival at or after each poll, then check its observation window.

    Pass one run at a time. Independent synthetic days can reuse both timestamps and bus IDs.
    Out-of-range estimates remain identifiable even if their window also extends past the data.
    """
    est = estimates_df.copy()
    arrivals = arrivals_df[[*KEY, "arrival_time"]].copy()
    for frame, ts in [(est, "polled_at"), (arrivals, "arrival_time")]:
        frame[ts] = pd.to_datetime(frame[ts], utc=True).dt.as_unit("ns")
        frame[KEY] = frame[KEY].astype("str")
    observed_until = est.polled_at.max()
    out = pd.merge_asof(est.sort_values("polled_at"), arrivals.sort_values("arrival_time"),
                        by=KEY, left_on="polled_at", right_on="arrival_time", direction="forward")
    poll, tau = out.polled_at, out.time_left_s
    bands = band_config()
    out["service_day"] = poll.dt.tz_convert(bands.timezone).dt.date
    out["band_group"] = poll.map({t: band_group(t) for t in poll.unique()})
    out["horizon_band"] = tau.map({t: prediction_horizon(t) for t in tau.unique()})
    predicted = poll + pd.to_timedelta(tau, unit="s")
    end = predicted + pd.Timedelta(seconds=_config().pairing_grace_s)
    out["outcome"] = "never_fulfilled"
    out.loc[out.arrival_time <= end, "outcome"] = "fulfilled"
    out.loc[end > observed_until, "outcome"] = "censored"
    out.loc[out.horizon_band.isna(), "outcome"] = "excluded"
    fulfilled = out.outcome == "fulfilled"
    out["arrival_time"] = out.arrival_time.where(fulfilled)
    error = (out.arrival_time - predicted).dt.total_seconds()
    out["error_s"] = error
    limits = _config().tolerance_s
    early = out.horizon_band.map({b: -lo for b, (lo, _) in limits.items()})
    late = out.horizon_band.map({b: hi for b, (_, hi) in limits.items()})
    out["within_tolerance"] = error.between(early, late).astype(float)
    out.loc[~fulfilled, "within_tolerance"] = float("nan")
    return out


def f4_metrics(outcomes_df: pd.DataFrame, by: list[str] = CELL) -> pd.DataFrame:
    """Group estimates; censor-only cells have zero evaluable rows and undefined shares."""
    data = outcomes_df.loc[outcomes_df.outcome != "excluded"].copy()
    data["censored"] = data.outcome == "censored"
    data["never"] = (data.outcome == "never_fulfilled").astype(float).where(~data.censored)
    data["abs_error"] = data.error_s.abs()
    return data.groupby(by, observed=True).agg(
        n=("never", "count"), n_censored=("censored", "sum"), mae_s=("abs_error", "mean"),
        median_signed_error_s=("error_s", "median"),
        share_within_tolerance=("within_tolerance", "mean"), share_never_fulfilled=("never", "mean")
    ).reset_index()
