<script lang="ts">
    import { flip } from "svelte/animate";
    import { fade, fly } from "svelte/transition";
    import { cubicInOut } from "svelte/easing";

    import { Button } from "../../lib/components/ui/button";

    let { scoreboard, onstart = undefined } = $props();
    let sortedScoreboard = $derived.by(() =>
        Array.of(...scoreboard.entries()).toSorted(([_a, a], [_b, b]) =>
            a.score < b.score ? 1 : a.score == b.score ? 0 : -1,
        ),
    );
</script>

<div
    in:fly={{ x: 1000, duration: 700, easing: cubicInOut }}
    out:fade
    class="w-dvw h-dvh flex justify-center items-center"
>
    <!-- TODO: improve this and make it have a background and a fixed height and shit -->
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

    <Button
        onclick={async () => {
            await fetch("http://localhost:8000/start");
            if (onstart) onstart();
        }}>Start game</Button
    >
</div>
