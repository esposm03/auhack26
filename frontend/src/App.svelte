<script lang="ts">
  import { SvelteMap } from "svelte/reactivity";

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
    }
  };

  ws.addEventListener("error", (e) => console.log(`ERROR`, e));
  ws.addEventListener("open", (e) => console.log("connected", e));
</script>

<section id="center">
  <table>
    <thead>
      <tr>
        <th>User</th>
        <th>Score</th>
      </tr>
    </thead>
    <tbody>
      {#each scoreboard as row (row[0])}
        <tr>
          <td>{row[0]}</td>
          <td>{row[1].score}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</section>

<style>
  table,
  tr,
  th,
  td {
    border: 1px solid black;
    border-collapse: collapse;
  }
</style>
