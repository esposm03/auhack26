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
    | {
        kind: "scoreboard_update";
        users: [string, number][];
    }
    | { kind: "scoreboard"; users: [string, number][] }
    | { kind: "timer", remaining: number, max: number }
    | { kind: "set_state_waiting" }
    | { kind: "show_question", question: string }
    | { kind: "show_score" }
    | { kind: "game_over"; winner: string; users?: [string, number][] }
    ;

type GameState = { state: "waiting" } | { state: "starting" }
    | { state: "questioning"; question: string }
    | { state: "show_score" }
    | { state: "game_over"; winner: string };