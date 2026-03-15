type ScoreboardEntry = {
    score: number;
    online: boolean;
};

type MultipleChoiceQuestion = {
    kind: "multiple_choice";
    text: string;
    choices: string[];
};

type SliderQuestion = {
    kind: "slider";
    text: string;
    min: number;
    max: number;
    step: number;
    unit: string;
};

type QuestionPayload = MultipleChoiceQuestion | SliderQuestion;

type MultipleChoiceReveal = {
    kind: "multiple_choice";
    correct_index: number;
};

type SliderReveal = {
    kind: "slider";
    correct_value: number;
};

type RevealPayload = MultipleChoiceReveal | SliderReveal;

type Msg =
    | {
        kind: "scoreboard_update";
        user: string;
        score: number;
    }
    | {
        kind: "scoreboard_update";
        users: [string, number][];
    }
    | { kind: "scoreboard"; users: [string, number][] }
    | { kind: "game_state"; state: string }
    | { kind: "timer", remaining: number, max: number }
    | { kind: "set_state_waiting" }
    | { kind: "show_question", question: QuestionPayload }
    | { kind: "reveal_answer"; reveal: RevealPayload }
    | { kind: "show_score" }
    | { kind: "game_over"; winner: string; users?: [string, number][] }
    ;

type GameState = { state: "waiting" } | { state: "starting" }
    | { state: "questioning"; question: QuestionPayload; reveal?: RevealPayload }
    | { state: "show_score" }
    | { state: "game_over"; winner: string };