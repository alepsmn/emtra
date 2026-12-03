"""F12 calibration and HTTP service parameters."""

from functools import cache

from pydantic import BaseModel, ConfigDict, Field

from emtra_common.config import CONFIG_DIR, load_model


class PassengerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alpha: float = Field(gt=0, lt=1)
    min_cell_size: int = Field(gt=0)
    host: str
    port: int
    publish_timeout_s: float = Field(gt=0)


@cache
def config() -> PassengerConfig:
    return load_model(CONFIG_DIR / "passenger_info.yaml", PassengerConfig)
