<script lang="ts">
    import { fade, scale, fly } from "svelte/transition";
    import { SvelteMap } from "svelte/reactivity";
    import ScoreboardList from "./ScoreboardList.svelte";

    let {
        scoreboard,
        winner,
    }: { scoreboard: SvelteMap<string, ScoreboardEntry>; winner: string } =
        $props();
</script>

<div
    in:fade={{ duration: 260 }}
    class="relative h-dvh w-dvw flex items-center justify-center overflow-hidden p-6"
>
    <div
        class="pointer-events-none absolute -left-16 -top-12 h-56 w-56 rounded-full bg-amber-300/25 blur-3xl"
    ></div>
    <div
        class="pointer-events-none absolute -bottom-16 -right-12 h-56 w-56 rounded-full bg-orange-300/25 blur-3xl"
    ></div>

    <section
        class="relative w-full max-w-3xl rounded-2xl border bg-card/80 p-6 shadow-sm backdrop-blur sm:p-8"
    >
        <div class="border-b pb-6">
            <p
                class="text-xs uppercase tracking-[0.22em] text-muted-foreground"
            >
                Finale
            </p>
            <div class="mt-3 flex items-center gap-4">
                <div
                    in:scale={{ duration: 320 }}
                    class="flex h-14 w-14 items-center justify-center rounded-full border border-amber-300 bg-amber-100 text-3xl"
                >
                    🏆
                </div>

                <div in:fly={{ y: 14, duration: 260 }}>
                    <h2 class="text-4xl font-black tracking-tight sm:text-5xl">
                        Game Over
                    </h2>
                    <p class="mt-2 text-base text-muted-foreground sm:text-lg">
                        Winner: <span class="font-bold text-amber-700"
                            >{winner}</span
                        >
                    </p>
                </div>
            </div>
        </div>

        <div class="mt-6">
            <h3 class="mb-3 text-lg font-semibold">Final standings</h3>
            <ScoreboardList {scoreboard} />
        </div>
    </section>
</div>
