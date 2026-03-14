<script lang="ts">
	import "./app.css";
	import { SvelteMap } from "svelte/reactivity";
	import { Button } from "./lib/components/ui/button";
	import Question from "./lib/components/Question.svelte";
	import WaitingToStart from "./lib/components/WaitingToStart.svelte";
	import GetReady from "./lib/components/GetReady.svelte";

	let scoreboard: SvelteMap<string, ScoreboardEntry> = new SvelteMap();
	const ws = new WebSocket("ws://127.0.0.1:8000/ws");

	ws.onmessage = (e) => {
		let parsed: Msg = JSON.parse(e.data);

		console.log("got message", parsed);

		if (parsed["kind"] == "scoreboard_update") {
			scoreboard.set(parsed.user, { score: parsed.score, online: true });
		} else if (parsed["kind"] == "scoreboard") {
			scoreboard.clear();

			for (const [user, score] of parsed.users) {
				scoreboard.set(user, { score, online: true });
			}
		} else if (parsed["kind"] == "timer") {
			timeRemaining = parsed.remaining;
			timeMax = parsed.max;
		} else if (parsed["kind"] == "set_state_waiting") {
			gameState = { state: "waiting" };
		} else if (parsed["kind"] == "show_question") {
			gameState = { state: "questioning", question: parsed.question };
			parsed.question;
		}
	};
	ws.addEventListener("error", (e) => console.log(`ERROR`, e));
	ws.addEventListener("open", (e) => console.log("connected", e));

	let timeRemaining = $state(30);
	let timeMax = $state(30);

	let gameState: GameState = $state({
		state: "starting",
	});
</script>

<Button
	type="button"
	onclick={() =>
		gameState.state == "waiting"
			? (gameState = {
					state: "questioning",
					question: "Which is better?",
				})
			: (gameState = { state: "waiting" })}>Update state</Button
>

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
	<Question question={gameState.question} {timeRemaining} {timeMax} />
{/if}
