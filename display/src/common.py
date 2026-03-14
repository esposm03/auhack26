from dataclasses import dataclass


@dataclass
class FrontendCommand:
    payload: str


@dataclass
class ControllerCommand:
    destination: str  # color code
    payload: str


@dataclass
class ControllerJoinEvent:
    color: str
