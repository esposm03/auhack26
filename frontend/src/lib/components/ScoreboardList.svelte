<script lang="ts">
    import { flip } from "svelte/animate";
    import { fade } from "svelte/transition";
    import { SvelteMap } from "svelte/reactivity";

    let { scoreboard }: { scoreboard: SvelteMap<string, ScoreboardEntry> } =
        $props();

    let sortedScoreboard = $derived.by(() =>
        Array.of(...scoreboard.entries())
            .toSorted(([_a, a], [_b, b]) =>
                a.score < b.score ? 1 : a.score == b.score ? 0 : -1,
            )
            .map(
                ([n, x]) =>
                    ["Controller " + n.slice(10), x] as [
                        string,
                        ScoreboardEntry,
                    ],
            ),
    );
</script>

<ol class="space-y-2">
    {#each sortedScoreboard as row (row[0])}
        <li
            in:fade={{ duration: 300 }}
            out:fade={{ duration: 300 }}
            animate:flip={{ duration: 350 }}
            class="rounded-md border bg-card px-4 py-2 text-lg"
        >
            <span class="font-semibold">{row[0]}</span>
            <span class="ml-2 text-muted-foreground">{row[1].score} pts</span>
        </li>
    {/each}
</ol>
