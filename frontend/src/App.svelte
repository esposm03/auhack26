<script lang="ts">
	import "./app.css";
	import { SvelteMap } from "svelte/reactivity";
	import Question from "./lib/components/Question.svelte";
	import WaitingToStart from "./lib/components/WaitingToStart.svelte";
	import GetReady from "./lib/components/GetReady.svelte";
	import ShowScore from "./lib/components/ShowScore.svelte";
	import GameOver from "./lib/components/GameOver.svelte";

	let scoreboard: SvelteMap<string, ScoreboardEntry> = new SvelteMap();

	const applyScoreboardUsers = (users: [string, number][]) => {
		scoreboard.clear();

		for (const [user, score] of users) {
			scoreboard.set(user, { score, online: true });
		}
	};

	const getTopScorer = () => {
		let entries = Array.of(...scoreboard.entries());
		if (entries.length === 0) return "Unknown";

		entries.sort(([_a, a], [_b, b]) => b.score - a.score);
		return entries[0][0];
	};

	const ws = new WebSocket("ws://127.0.0.1:8000/ws");

	ws.onmessage = (e) => {
		let parsed: Msg = JSON.parse(e.data);

		console.log("got message", parsed);

		if (parsed["kind"] == "scoreboard_update") {
			if ("users" in parsed) {
				applyScoreboardUsers(parsed.users);
			} else {
				scoreboard.set(parsed.user, {
					score: parsed.score,
					online: true,
				});
			}
		} else if (parsed["kind"] == "scoreboard") {
			applyScoreboardUsers(parsed.users);
		} else if (parsed["kind"] == "timer") {
			timeRemaining = parsed.remaining;
			timeMax = parsed.max;
		} else if (parsed["kind"] == "game_state") {
			if (parsed.state === "waiting") {
				gameState = { state: "waiting" };
			} else if (parsed.state === "starting") {
				gameState = { state: "starting" };
			} else if (parsed.state === "showing_score") {
				gameState = { state: "show_score" };
			}
		} else if (parsed["kind"] == "set_state_waiting") {
			gameState = { state: "waiting" };
		} else if (parsed["kind"] == "show_question") {
			gameState = { state: "questioning", question: parsed.question };
		} else if (parsed["kind"] == "reveal_answer") {
			if (gameState.state === "questioning") {
				gameState = {
					state: "questioning",
					question: gameState.question,
					reveal: parsed.reveal,
				};
			}
		} else if (parsed["kind"] == "show_score") {
			gameState = { state: "show_score" };
		} else if (parsed["kind"] == "game_over") {
			if (parsed.users) {
				applyScoreboardUsers(parsed.users);
			}

			gameState = {
				state: "game_over",
				winner: parsed.winner || getTopScorer(),
			};
		}
	};
	ws.addEventListener("error", (e) => console.log(`ERROR`, e));
	ws.addEventListener("open", (e) => console.log("connected", e));

	let timeRemaining = $state(30);
	let timeMax = $state(30);

	let gameState: GameState = $state({
		state: "waiting",
	});
</script>

{#if gameState.state == "waiting"}
	<WaitingToStart
		{scoreboard}
		onstart={() => (gameState = { state: "starting" })}
	/>
{/if}

{#if gameState.state == "starting"}
	<GetReady />
{/if}

{#if gameState.state == "questioning"}
	<Question
		question={gameState.question}
		reveal={gameState.reveal}
		{timeRemaining}
		{timeMax}
	/>
{/if}

{#if gameState.state == "show_score"}
	<ShowScore {scoreboard} />
{/if}

{#if gameState.state == "game_over"}
	<GameOver {scoreboard} winner={gameState.winner} />
{/if}
