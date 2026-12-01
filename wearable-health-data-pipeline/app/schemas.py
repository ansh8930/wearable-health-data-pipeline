from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field
class ReadingIn(BaseModel):
    device_id: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    heart_rate: int = Field(ge=25, le=240)
    spo2: int = Field(ge=50, le=100)
    accel_x: float = Field(ge=-100, le=100)
    accel_y: float = Field(ge=-100, le=100)
    accel_z: float = Field(ge=-100, le=100)
class ReadingOut(ReadingIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reading_id: int
    device_id: str
    kind: str
    message: str
    created_at: datetime
