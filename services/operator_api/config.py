"""OperatorAPI parameters (config/operator_api.yaml)."""

from pydantic import BaseModel, ConfigDict

from emtra_common.config import CONFIG_DIR, load_model


class OperatorApiConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    host: str
    port: int
    publish_timeout_s: float


def load_operator_api_config() -> OperatorApiConfig:
    return load_model(CONFIG_DIR / "operator_api.yaml", OperatorApiConfig)
