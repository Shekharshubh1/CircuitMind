"""Validated boundaries. All internal numbers use volts, hertz, ohms, farads and henries."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Kind = Literal["lowpass", "highpass", "bandpass", "divider", "amplifier"]
AC = {"lowpass", "highpass", "bandpass"}
PARTS = {
    "lowpass": ("R1", "C1"), "highpass": ("C1", "R1"),
    "bandpass": ("L1", "C1", "R1"), "divider": ("R1", "R2"),
    "amplifier": ("R1", "R2"),
}
LIMITS = {"R": (1.0, 10e6), "C": (1e-12, 1e-3), "L": (1e-6, 1.0)}
NAMES = {"lowpass": "RC low-pass", "highpass": "RC high-pass",
         "bandpass": "RLC band-pass", "divider": "Voltage divider",
         "amplifier": "Non-inverting amplifier"}
UNITS = {"lowpass": "Hz", "highpass": "Hz", "bandpass": "Hz",
         "divider": "V", "amplifier": "V/V"}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Design(StrictModel):
    kind: Kind
    target: float = Field(gt=0, le=1e6)
    vin: float = Field(default=5, ge=0.01, le=24)
    tolerance: float = Field(default=2, ge=0.01, le=20)
    series: Literal["E12", "E24"] = "E24"
    parts: dict[str, float] = Field(default_factory=dict, max_length=3)

    @model_validator(mode="after")
    def feasible(self):
        if self.kind in AC and self.target < 1:
            raise ValueError("Choose a frequency between 1 Hz and 1 MHz.")
        if self.kind == "divider" and not 0.001 <= self.target < self.vin:
            raise ValueError("Set divider output to at least 1 mV and below the input.")
        if self.kind == "amplifier" and not 1 < self.target <= 100:
            raise ValueError("Choose a non-inverting gain above 1 and up to 100.")
        for name, value in self.parts.items():
            if name not in PARTS[self.kind]:
                raise ValueError(f"{name} is not part of this circuit.")
            lo, hi = LIMITS[name[0]]
            if not lo <= value <= hi:
                raise ValueError(f"{name} must be between {lo:g} and {hi:g} in SI units.")
        return self


class Observation(StrictModel):
    metric: Literal["output", "current", "phase", "upper"]
    value: float = Field(ge=-180, le=1e8)

    @model_validator(mode="after")
    def bounds(self):
        if self.metric == "phase" and self.value > 180:
            raise ValueError("Phase must be between -180° and 180°.")
        if self.metric != "phase" and self.value < 0:
            raise ValueError("Use a non-negative magnitude.")
        return self


class Diagnosis(StrictModel):
    design: Design
    observations: list[Observation] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def unique_metrics(self):
        metrics = [o.metric for o in self.observations]
        if len(metrics) != len(set(metrics)):
            raise ValueError("Use one reading per measurement.")
        if self.design.kind not in AC and set(metrics) & {"phase", "upper"}:
            raise ValueError("Frequency readings apply only to filters.")
        return self
