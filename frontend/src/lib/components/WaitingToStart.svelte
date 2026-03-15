<script lang="ts">
    import { fade, fly } from "svelte/transition";
    import { cubicInOut } from "svelte/easing";
    import { SvelteMap } from "svelte/reactivity";

    import { Button } from "./ui/button";
    import ScoreboardList from "./ScoreboardList.svelte";

    let {
        scoreboard,
        onstart = undefined,
    }: {
        scoreboard: SvelteMap<string, ScoreboardEntry>;
        onstart?: () => void;
    } = $props();

    let starting = $state(false);
    let startError = $state<string | null>(null);

    let playerCount = $derived(scoreboard.size);

    const startGame = async () => {
        if (starting) return;

        startError = null;
        starting = true;

        try {
            const res = await fetch("http://localhost:8000/start");
            if (!res.ok) {
                throw new Error(`Start request failed (${res.status})`);
            }

            if (onstart) onstart();
        } catch (err) {
            startError =
                err instanceof Error
                    ? err.message
                    : "Could not start game. Please try again.";
        } finally {
            starting = false;
        }
    };
</script>

<div
    in:fly={{ x: 1000, duration: 700, easing: cubicInOut }}
    out:fade
    class="w-dvw h-dvh flex justify-center items-center p-6"
>
    <div
        class="w-full max-w-3xl rounded-2xl border bg-card/70 p-6 shadow-sm backdrop-blur sm:p-8"
    >
        <div
            class="flex flex-wrap items-center justify-between gap-3 border-b pb-5"
        >
            <div>
                <h1 class="text-4xl font-bold tracking-tight sm:text-5xl">
                    eatTHEmarket
                </h1>
                <p class="mt-1 text-sm text-muted-foreground sm:text-base">
                    Lobby is open. Waiting for the next round to begin.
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
                <div
                    class="rounded-lg border border-dashed p-6 text-center text-muted-foreground"
                >
                    No players on the board yet.
                </div>
            {:else}
                <ScoreboardList {scoreboard} />
            {/if}
        </div>

        {#if startError}
            <p class="mt-4 text-sm text-destructive">{startError}</p>
        {/if}

        <div class="mt-6 flex items-center justify-between gap-3">
            <p class="text-sm text-muted-foreground">
                {#if starting}
                    Starting game...
                {:else}
                    Press start when everyone is ready.
                {/if}
            </p>

            <Button
                onclick={startGame}
                disabled={starting || playerCount === 0}
            >
                {starting ? "Starting..." : "Start game"}
            </Button>
        </div>
    </div>
</div>
