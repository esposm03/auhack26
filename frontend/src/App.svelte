<script lang="ts">
	import "./app.css";
	import { SvelteMap } from "svelte/reactivity";
	import { Button } from "./lib/components/ui/button";
	import Question from "./lib/components/Question.svelte";
	import Scoreboard from "./lib/components/Scoreboard.svelte";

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
		} else if (parsed["kind"] == "game_state") {
			gameState = parsed.state;
		}
	};
	ws.addEventListener("error", (e) => console.log(`ERROR`, e));
	ws.addEventListener("open", (e) => console.log("connected", e));

	let timeRemaining = $state(30);
	let timeMax = $state(30);
	let visible = $state(false);

	let gameState = $state("waiting");
	let index = 0;
</script>

<Button
	type="button"
	onclick={() =>
		gameState == "waiting"
			? (gameState = "questioning")
			: (gameState = "waiting")}>Update state</Button
>
<Button
	type="button"
	onclick={() => {
		index += 1;
		scoreboard.set("palle" + index, { online: true, score: index });
	}}>Add user</Button
>
<Button
	type="button"
	onclick={() =>
		scoreboard.set("palle" + index, {
			online: true,
			score: scoreboard.get("palle" + index)!.score / 2,
		})}>Edit user</Button
>

{#if gameState == "waiting"}
	<Scoreboard {scoreboard} />
{/if}

{#if gameState == "questioning"}
	<Question visible={true} {timeRemaining} {timeMax} />
{/if}
