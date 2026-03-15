import asyncio
import csv
import logging
import os
import random
import time
from collections import defaultdict
from dataclasses import dataclass

import common
from common import (
    ControllerCommand,
    FrontendCommand,
    PickQuestionEvent,
    PlayerMadeChoiceCmd,
    ScoreUpdateCmd,
    ShowQuestionCmd,
    ShowScoreCmd,
)

logger = logging.getLogger(__name__)


@dataclass
class SliderChoice:
    percent: float
    value: float
    when: float


@dataclass
class MultipleChoicesChoice:
    answer: int
    when: float
    awarded: bool = False


@dataclass
class MultipleChoiceQuestion:
    text: str
    choices: list[str]
    correct: int
    asked_at: float
    max_time: int

    def toJSON(self, gen_q):
        return {
            "kind": "multiple_choice",
            "text": gen_q.text,
            "choices": gen_q.choices,
        }


@dataclass
class SliderQuestion:
    text: str
    min_value: float
    max_value: float
    step: float
    unit: str
    correct: float
    asked_at: float
    max_time: int

    def toJSON(self, gen_q):
        return {
            "kind": "slider",
            "text": gen_q.text,
            "min": gen_q.min_value,
            "max": gen_q.max_value,
            "step": gen_q.step,
            "unit": gen_q.unit,
        }


class StateMachine:
    incoming: asyncio.Queue
    to_frontend: asyncio.Queue[FrontendCommand]
    to_controllers: asyncio.Queue[ControllerCommand]

    scoreboard: dict[str, int]
    game_state: str
    num_remaining_questions: int
    question: None | MultipleChoiceQuestion | SliderQuestion
    choices: dict[str, SliderChoice | MultipleChoicesChoice]

    def __init__(
        self,
        incoming: asyncio.Queue,
        to_frontend: asyncio.Queue,
        to_controllers: asyncio.Queue,
    ):
        self.incoming = incoming
        self.to_frontend = to_frontend
        self.to_controllers = to_controllers

        self.scoreboard = {}
        self.game_state = "waiting"
        self.choices = {}
        self.latest_slider_values = {}
        self.question = None
        self.num_remaining_questions = 4

        asyncio.create_task(self.driver())

    async def driver(self):
        while True:
            try:
                msg = await self.incoming.get()
            except asyncio.QueueShutDown:
                break

            fe_cmds = []
            mqtt_cmds = []
            match self.game_state:
                case "waiting":
                    fe_cmds, mqtt_cmds = self.handle_waiting(msg)
                case "starting":
                    fe_cmds, mqtt_cmds = self.handle_starting(msg)
                case "questioning":
                    fe_cmds, mqtt_cmds = self.handle_questioning(msg)
                case "showing_score":
                    fe_cmds, mqtt_cmds = self.handle_showing_score(msg)
                case "game_finished":
                    fe_cmds, mqtt_cmds = self.handle_game_finished(msg)

            coros = []
            for cmd in mqtt_cmds:
                coros.append(asyncio.create_task(self.to_controllers.put(cmd)))
            for cmd in fe_cmds:
                coros.append(asyncio.create_task(self.to_frontend.put(cmd)))
            if len(coros) > 0:
                await asyncio.wait(coros)

    def delay(self, seconds: float, event):
        async def palle():
            await asyncio.sleep(seconds)
            await self.incoming.put(event)

        asyncio.create_task(palle())

    def pick_question(self) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        self.game_state = "questioning"
        self.question = generate_question()
        self.choices = {}
        self.latest_slider_values = {}

        total = self.question.max_time
        for i in range(total - 1):
            self.delay(total - i - 1, common.TimerEvent(remaining=i + 1, max=total))
        self.delay(total, common.TimeUpEvent())
        return [
            common.TimerCmd(remaining=total, max=total),
            ShowQuestionCmd(question=self.question.toJSON(self.question)),
        ], [ControllerCommand(payload="new_round")]

    @staticmethod
    def _clamp(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    @staticmethod
    def _slider_percent_to_value(
        percent: float, minimum: float, maximum: float
    ) -> float:
        return minimum + (percent / 100.0) * (maximum - minimum)

    @staticmethod
    def _button_to_index(raw_button: str) -> int | None:
        direct = {
            "button1": 0,
            "button2": 1,
            "button3": 2,
            "button4": 3,
        }
        return direct[raw_button]

    def handle_waiting(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case (
                common.ButtonPressedEvent()
                | common.SliderValueEvent()
                | common.ControllerJoinEvent()
            ):
                if event.color not in self.scoreboard:
                    logger.info(f"Controller joined: {event.color}")
                    self.scoreboard[event.color] = 0
                    return [
                        ScoreUpdateCmd(user=event.color, score=0),
                    ], []
                return [], []
            case common.StartGameEvent():
                logger.info("Starting game")
                self.game_state = "starting"
                self.delay(5, PickQuestionEvent())
                return [], []
            case common.PickQuestionEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_starting(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent() | common.SliderValueEvent():
                return [], []
            case common.PickQuestionEvent():
                return self.pick_question()
            case common.StartGameEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_questioning(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent():
                if self.question is None:
                    return [], []

                elif isinstance(self.question, SliderQuestion):
                    if event.color in self.choices:
                        return [], []

                    latest = self.latest_slider_values.get(event.color)
                    if latest is None:
                        return [], []

                    now = time.time()
                    self.choices[event.color] = SliderChoice(
                        percent=latest["slider_percent"],
                        value=latest["slider_value"],
                        when=now,
                    )
                    return [PlayerMadeChoiceCmd(player=event.color)], [
                        ControllerCommand(destination=event.color, payload="lockin")
                    ]

                elif isinstance(self.question, MultipleChoiceQuestion):
                    if event.color in self.choices:
                        return [], []

                    answer_idx = self._button_to_index(event.button)
                    if answer_idx is None or answer_idx >= len(self.question.choices):
                        logger.warning(f"Invalid button payload: {event.button!r}")
                        return [], []

                    now = time.time()
                    self.choices[event.color] = MultipleChoicesChoice(
                        answer=answer_idx, when=now
                    )

                    fe_cmds: list[FrontendCommand] = [
                        PlayerMadeChoiceCmd(player=event.color)
                    ]

                    if answer_idx == self.question.correct:
                        self.scoreboard.setdefault(event.color, 0)
                        pts = max(
                            0,
                            int(
                                10 * self.question.max_time
                                - (now - self.question.asked_at)
                            ),
                        )
                        self.scoreboard[event.color] += pts
                        x = self.choices[event.color]
                        assert isinstance(x, MultipleChoicesChoice)
                        x.awarded = True
                        fe_cmds.append(
                            ScoreUpdateCmd(
                                user=event.color, score=self.scoreboard[event.color]
                            )
                        )

                    return fe_cmds, [
                        ControllerCommand(payload="lockin", destination=event.color)
                    ]
            case common.SliderValueEvent():
                if not isinstance(self.question, SliderQuestion):
                    return [], []

                if event.color in self.choices:
                    return [], []

                slider_percent = self._clamp(float(event.value), 0.0, 100.0)
                slider_value = self._slider_percent_to_value(
                    slider_percent,
                    self.question.min_value,
                    self.question.max_value,
                )
                self.latest_slider_values[event.color] = {
                    "slider_percent": slider_percent,
                    "slider_value": slider_value,
                    "when": time.time(),
                }
                return [], []
            case common.TimerEvent():
                return [common.TimerCmd(remaining=event.remaining, max=event.max)], []
            case common.TimeUpEvent():
                assert self.question is not None
                for color, x in self.choices.items():
                    self.scoreboard.setdefault(color, 0)
                    if isinstance(self.question, MultipleChoiceQuestion):
                        assert isinstance(x, MultipleChoicesChoice)
                        if x.awarded:
                            continue
                        if x.answer != self.question.correct:
                            continue

                        pts = max(
                            0,
                            int(
                                10 * self.question.max_time
                                - (x.when - self.question.asked_at)
                            ),
                        )
                    else:
                        span = self.question.max_value - self.question.min_value
                        if span <= 0:
                            continue

                        assert isinstance(x, SliderChoice)
                        slider_value = x.value
                        if slider_value is None:
                            continue

                        normalized_error = (
                            abs(slider_value - self.question.correct) / span
                        )
                        accuracy = max(0.0, 1.0 - normalized_error)
                        pts = int(10 * self.question.max_time * accuracy)

                    self.scoreboard[color] += pts

                if isinstance(self.question, MultipleChoiceQuestion):
                    reveal_payload = {
                        "kind": "multiple_choice",
                        "correct_index": self.question.correct,
                    }
                else:
                    reveal_payload = {
                        "kind": "slider",
                        "correct_value": self.question.correct,
                    }

                fe_cmds = [
                    common.TimerCmd(remaining=0, max=self.question.max_time),
                    common.ScoreboardCmd(scoreboard=self.scoreboard),
                    common.RevealAnswerCmd(reveal=reveal_payload),
                ]
                co_cmds = []
                q = self.question
                if isinstance(self.question, MultipleChoiceQuestion):
                    for [k, v] in self.choices.items():
                        assert isinstance(v, MultipleChoicesChoice)
                        co_cmds.append(
                            ControllerCommand(
                                payload="correct"
                                if self.question.correct == v.answer
                                else "wrong",
                                destination=k,
                            )
                        )
                if isinstance(q, SliderQuestion):
                    try:
                        minerr = min(
                            self.choices,
                            key=lambda x: abs(self.choices[x].value - q.correct),  # pyright: ignore[reportAttributeAccessIssue]
                        )

                        for k in self.choices.keys():
                            co_cmds.append(
                                ControllerCommand(
                                    payload="correct" if k == minerr else "wrong",
                                    destination=k,
                                )
                            )
                    except ValueError:
                        pass

                self.game_state = "showing_score"
                self.delay(2, common.SendScoreboardEvent())
                return fe_cmds, co_cmds
            case (
                common.StartGameEvent()
                | common.PickQuestionEvent()
                | common.SendScoreboardEvent()
            ):
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

        return [], []

    def handle_showing_score(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent() | common.SliderValueEvent():
                return [], []
            case common.SendScoreboardEvent():
                if self.num_remaining_questions > 0:
                    self.num_remaining_questions -= 1
                    self.delay(5, common.PickQuestionEvent())
                    return [
                        common.ScoreboardCmd(scoreboard=self.scoreboard),
                        ShowScoreCmd(),
                    ], []
                else:
                    winner = max(self.scoreboard.items(), key=lambda x: x[1])[0]
                    self.game_state = "game_finished"
                    self.delay(15, common.GoToWaitingEvent())
                    return [common.GameOverCmd(winner=winner)], [
                        common.ControllerCommand("game_over")
                    ]
            case common.PickQuestionEvent():
                return self.pick_question()
            case common.StartGameEvent() | common.TimeUpEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_game_finished(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent() | common.SliderValueEvent():
                return [], []
            case common.GoToWaitingEvent():
                self.game_state = "waiting"
                self.scoreboard = {player: 0 for player in self.scoreboard}
                self.num_remaining_questions = 4
                self.question = None
                self.choices = {}
                self.latest_slider_values = {}
                return [
                    common.SetStateWaitingCmd(),
                    common.ScoreboardCmd(scoreboard=self.scoreboard),
                ], []
            case (
                common.StartGameEvent()
                | common.PickQuestionEvent()
                | common.TimeUpEvent()
            ):
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def get_scoreboard(self) -> dict[str, int]:
        return self.scoreboard

    def get_gamestate(self):
        if self.game_state == "waiting" or self.game_state == "starting":
            return {"kind": "game_state", "state": self.game_state}
        elif self.game_state == "questioning":
            if isinstance(self.question, SliderQuestion):
                k = {
                    "kind": "slider",
                    "text": self.question.text,
                    "min": self.question.min_value,
                    "max": self.question.max_value,
                    "step": self.question.step,
                    "unit": self.question.unit,
                }
            elif isinstance(self.question, MultipleChoiceQuestion):
                k = {
                    "kind": "multiple_choice",
                    "text": self.question.text,
                    "choices": self.question.choices,
                }
            else:
                raise Exception()
            return {"kind": "show_question", "question": k}
        return self.game_state


GeneratedQuestion = MultipleChoiceQuestion | SliderQuestion


ZONES = {
    "AT": "Austria",
    "BE": "Belgium",
    "CH": "Switzerland",
    "CZ": "Czech Republic",
    "DE": "Germany",
    "DK1": "Denmark",
    "FR": "France",
    "NL": "Netherlands",
    "PL": "Poland",
}


def _get_annual_load(zone: str) -> float:
    filepath = f"data/total-load/{zone}-total-load.csv"
    if not os.path.exists(filepath):
        return 0.0

    total = 0.0
    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    total += float(row[1])
                except ValueError:
                    pass
    return total


def _get_spot_prices(zone: str) -> list[float]:
    filepath = f"data/spot-price/{zone}-spot-price.csv"
    if not os.path.exists(filepath):
        return []

    prices: list[float] = []
    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    prices.append(float(row[1]))
                except ValueError:
                    pass
    return prices


def _quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(values)
    idx = int(q * (len(sorted_values) - 1))
    return sorted_values[idx]


def q_annual_load() -> GeneratedQuestion:
    """Generates a question comparing annual consumption between two random countries."""
    zones = random.sample(list(ZONES.keys()), 2)
    z1, z2 = zones[0], zones[1]

    load1 = _get_annual_load(z1)
    load2 = _get_annual_load(z2)

    # In the rare event of a tie or missing data, default to first option just to have an answer,
    # though with real data load1 != load2 is almost guaranteed.
    ans_idx = 0 if load1 > load2 else 1

    return MultipleChoiceQuestion(
        text=f"Who consumes more electricity annually: {ZONES[z1]} or {ZONES[z2]}?",
        choices=[ZONES[z1], ZONES[z2]],
        correct=ans_idx,
        asked_at=time.time(),
        max_time=15,
    )


def _has_negative_prices(zone: str) -> bool:
    filepath = f"data/spot-price/{zone}-spot-price.csv"
    if not os.path.exists(filepath):
        return False

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    if float(row[1]) < 0:
                        return True
                except ValueError:
                    pass
    return False


def q_negative_prices() -> GeneratedQuestion:
    """Generates a question about whether a specific country experiences negative spot prices."""
    zone = random.choice(list(ZONES.keys()))
    has_neg = _has_negative_prices(zone)

    return MultipleChoiceQuestion(
        text=f"True or False: In {ZONES[zone]}, spot prices sometimes drop below zero when there is too much sun and wind.",
        choices=["True", "False"],
        correct=0 if has_neg else 1,
        asked_at=time.time(),
        max_time=15,
    )


def _get_lowest_load_time(zone: str) -> int:
    filepath = f"data/total-load/{zone}-total-load.csv"
    if not os.path.exists(filepath):
        return 12  # fallback

    hourly_sums = defaultdict(float)
    hourly_counts = defaultdict(int)

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[1].strip():
                try:
                    hour = int(row[0].split("T")[1].split(":")[0])
                    hourly_sums[hour] += float(row[1])
                    hourly_counts[hour] += 1
                except (ValueError, IndexError):
                    pass

    if not hourly_counts:
        return 12

    hourly_averages = {h: hourly_sums[h] / hourly_counts[h] for h in hourly_counts}
    return min(hourly_averages, key=hourly_averages.get)


def q_lowest_load_time() -> GeneratedQuestion:
    """Generates a question asking when a country's total load is lowest."""
    zone = random.choice(list(ZONES.keys()))
    lowest_hour = _get_lowest_load_time(zone)

    # Generate some plausible wrong times
    wrong_hours = set()
    while len(wrong_hours) < 3:
        h = random.randint(0, 23)
        if h != lowest_hour:
            wrong_hours.add(h)

    choices = [f"{lowest_hour:02d}:00"] + [f"{h:02d}:00" for h in wrong_hours]
    random.shuffle(choices)

    correct_idx = choices.index(f"{lowest_hour:02d}:00")

    return MultipleChoiceQuestion(
        text=f"You've landed in {ZONES[zone]}. At what time of day is their total load usually the lowest?",
        choices=choices,
        correct=correct_idx,
        asked_at=time.time(),
        max_time=15,
    )


def q_slider_annual_load_estimate() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    annual_load_gwh = _get_annual_load(zone) / 1000.0
    upper = max(100.0, round(annual_load_gwh * 1.25, -1))
    return SliderQuestion(
        text=f"Estimate the annual total load for {ZONES[zone]}.",
        min_value=0.0,
        max_value=upper,
        step=1.0,
        unit="GWh",
        correct=annual_load_gwh,
        asked_at=time.time(),
        max_time=15,
    )


def q_slider_negative_price_share() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    if not prices:
        share = 0.0
    else:
        negative_count = sum(1 for p in prices if p < 0)
        share = (negative_count / len(prices)) * 100.0

    return SliderQuestion(
        text=f"Estimate the share of hours with negative spot prices in {ZONES[zone]}.",
        min_value=0.0,
        max_value=100.0,
        step=0.5,
        unit="%",
        correct=share,
        asked_at=time.time(),
        max_time=15,
    )


def q_slider_lowest_hour_estimate() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    lowest_hour = float(_get_lowest_load_time(zone))

    return SliderQuestion(
        text=f"Estimate the hour when {ZONES[zone]} has the lowest average load.",
        min_value=0.0,
        max_value=23.0,
        step=1.0,
        unit="hour",
        correct=lowest_hour,
        asked_at=time.time(),
        max_time=15,
    )


def q_slider_spot_price_median() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    median_price = _quantile(prices, 0.5)

    return SliderQuestion(
        text=f"Estimate the median spot price in {ZONES[zone]}.",
        min_value=-100.0,
        max_value=300.0,
        step=1.0,
        unit="EUR/MWh",
        correct=median_price,
        asked_at=time.time(),
        max_time=15,
    )


def q_slider_spot_price_peak() -> GeneratedQuestion:
    zone = random.choice(list(ZONES.keys()))
    prices = _get_spot_prices(zone)
    peak_price = max(prices) if prices else 0.0
    upper = max(200.0, round(peak_price * 1.1, -1))

    return SliderQuestion(
        text=f"Estimate the highest spot price reached in {ZONES[zone]}.",
        min_value=0.0,
        max_value=upper,
        step=1.0,
        unit="EUR/MWh",
        correct=peak_price,
        asked_at=time.time(),
        max_time=15,
    )


def generate_question() -> GeneratedQuestion:
    """
    Randomly selects a generic question generator, executes it against the
    actual dataset, and returns a MultipleChoiceQuestion equivalent.
    """
    generators = [
        q_annual_load,
        q_negative_prices,
        q_lowest_load_time,
        q_slider_annual_load_estimate,
        q_slider_negative_price_share,
        q_slider_lowest_hour_estimate,
        q_slider_spot_price_median,
        q_slider_spot_price_peak,
    ]

    # Pick a random question generator and execute it
    generator_func = random.choice(generators)
    return generator_func()
