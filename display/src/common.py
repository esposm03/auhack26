import json
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class FrontendCommand(ABC):
    @abstractmethod
    def toJSON(self) -> str:
        pass


@dataclass
class ScoreUpdateCmd(FrontendCommand):
    user: str
    score: int

    def toJSON(self) -> str:
        return json.dumps(
            {
                "kind": "scoreboard_update",
                "user": self.user,
                "score": self.score,
            }
        )


@dataclass
class ShowQuestionCmd(FrontendCommand):
    question: str

    def toJSON(self) -> str:
        return json.dumps({"kind": "show_question", "question": self.question})


@dataclass
class ScoreboardCmd(FrontendCommand):
    scoreboard: dict[str, int]

    def toJSON(self) -> str:
        return json.dumps(
            {"kind": "scoreboard_update", "users": list(self.scoreboard.items())}
        )


@dataclass
class ControllerCommand:
    destination: str  # color code
    payload: str


@dataclass
class ControllerJoinEvent:
    color: str


class StartGameEvent:
    pass


class PickQuestionEvent:
    pass
