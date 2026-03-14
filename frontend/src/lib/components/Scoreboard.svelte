<script lang="ts">
    import { flip } from "svelte/animate";
    import type { SvelteMap } from "svelte/reactivity";
    import { fade } from "svelte/transition";

    let { scoreboard }: { scoreboard: SvelteMap<string, ScoreboardEntry> } =
        $props();
    let sortedScoreboard = $derived.by(() =>
        Array.of(...scoreboard.entries()).toSorted(([_a, a], [_b, b]) =>
            a.score < b.score ? 1 : a.score == b.score ? 0 : -1,
        ),
    );
</script>

<ol>
    {#each sortedScoreboard as row (row[0])}
        <li
            in:fade={{ duration: 500 }}
            out:fade={{ duration: 500 }}
            animate:flip={{ duration: 500 }}
        >
            {row[0]} - {row[1].score}
        </li>
    {/each}
</ol>
