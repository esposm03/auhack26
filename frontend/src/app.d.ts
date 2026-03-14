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
    | { kind: "game_state", state: 'waiting' }
    ;