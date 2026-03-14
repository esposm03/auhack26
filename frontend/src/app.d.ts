type ScoreboardEntry = {
    score: number;
    online: boolean;
};

type Msg =
    | {
        kind: "scoreboard_update";
        user: string;
        score: number;
    }
    | { kind: "scoreboard"; users: [string, number][] }
    | { kind: "timer", remaining: number, max: number }
    | { kind: "set_state_waiting" }
    | { kind: "show_question", question: string }
    ;

type GameState = { state: "waiting" } | { state: "starting" }
    | { state: "questioning"; question: string };