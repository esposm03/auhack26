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
    question: dict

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
class PlayerMadeChoiceCmd(FrontendCommand):
    player: str

    def toJSON(self) -> str:
        return json.dumps({"kind": "player_made_choice", "user": self.player})


@dataclass
class TimerCmd(FrontendCommand):
    remaining: int
    max: int

    def toJSON(self) -> str:
        return json.dumps(
            {"kind": "timer", "remaining": self.remaining, "max": self.max}
        )


class ShowScoreCmd(FrontendCommand):
    def toJSON(self) -> str:
        return json.dumps({"kind": "show_score"})


@dataclass
class RevealAnswerCmd(FrontendCommand):
    reveal: dict

    def toJSON(self) -> str:
        return json.dumps({"kind": "reveal_answer", "reveal": self.reveal})


class SetStateWaitingCmd(FrontendCommand):
    def toJSON(self) -> str:
        return json.dumps({"kind": "set_state_waiting"})


@dataclass
class GameOverCmd(FrontendCommand):
    winner: str

    def toJSON(self) -> str:
        return json.dumps({"kind": "game_over", "winner": self.winner})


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


@dataclass
class ButtonPressedEvent:
    color: str
    button: str


@dataclass
class SliderValueEvent:
    color: str
    value: float
    """between 0 and 100"""


class TimeUpEvent:
    pass


class SendScoreboardEvent:
    pass


class GoToWaitingEvent:
    pass


@dataclass
class TimerEvent:
    remaining: int
    max: int
