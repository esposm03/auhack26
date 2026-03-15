<script lang="ts">
    import * as Card from "./ui/card";
    import { fade, fly } from "svelte/transition";
    import { SvelteMap } from "svelte/reactivity";
    import ScoreboardList from "./ScoreboardList.svelte";

    let { scoreboard }: { scoreboard: SvelteMap<string, ScoreboardEntry> } =
        $props();

    let playerCount = $derived(scoreboard.size);
</script>

<div
    in:fade={{ duration: 220 }}
    out:fade={{ duration: 180 }}
    class="h-dvh w-dvw flex items-center justify-center p-6"
>
    <div
        class="w-full max-w-3xl rounded-2xl border bg-card/70 p-6 shadow-sm backdrop-blur sm:p-8"
    >
        <div
            in:fly={{ y: 16, duration: 250 }}
            class="flex flex-wrap items-start justify-between gap-3 border-b pb-5"
        >
            <div>
                <p
                    class="text-xs uppercase tracking-[0.22em] text-muted-foreground"
                >
                    Round Complete
                </p>
                <h2 class="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
                    Time is up
                </h2>
                <p class="mt-2 text-sm text-muted-foreground sm:text-base">
                    Leaderboard locked for this question. Waiting for the next
                    command.
                </p>
            </div>

            <div
                class="rounded-full border px-3 py-1 text-sm text-muted-foreground"
            >
                {playerCount}
                {playerCount === 1 ? "player" : "players"}
            </div>
        </div>

        <div class="mt-6 min-h-48">
            {#if playerCount === 0}
                <Card.Root class="border-dashed">
                    <Card.Content
                        class="py-8 text-center text-muted-foreground"
                    >
                        Waiting for scores to arrive...
                    </Card.Content>
                </Card.Root>
            {:else}
                <ScoreboardList {scoreboard} />
            {/if}
        </div>
    </div>
</div>
