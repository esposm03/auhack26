<script lang="ts">
    import { fade, fly, scale } from "svelte/transition";
</script>

<section
    in:fade={{ duration: 200 }}
    out:fade={{ duration: 180 }}
    class="relative h-dvh w-dvw overflow-hidden"
>
    <div
        class="pointer-events-none absolute -left-20 top-10 h-64 w-64 rounded-full bg-cyan-300/25 blur-3xl"
    ></div>
    <div
        class="pointer-events-none absolute -right-20 bottom-10 h-72 w-72 rounded-full bg-emerald-300/20 blur-3xl"
    ></div>

    <div class="relative flex h-full items-center justify-center p-6">
        <div
            in:fly={{ y: 20, duration: 280 }}
            class="w-full max-w-2xl rounded-2xl border bg-card/80 p-8 text-center shadow-sm backdrop-blur"
        >
            <p
                class="text-xs uppercase tracking-[0.24em] text-muted-foreground"
            >
                Next Round
            </p>

            <h1 class="mt-3 text-5xl font-black tracking-tight sm:text-6xl">
                Get Ready
            </h1>

            <p
                class="mx-auto mt-4 max-w-xl text-sm text-muted-foreground sm:text-base"
            >
                The next question is loading. Focus up and prepare your answer.
            </p>

            <div class="mt-8 flex items-center justify-center gap-3">
                <span
                    in:scale={{ duration: 240 }}
                    class="h-3 w-3 rounded-full bg-primary ready-dot ready-dot-1"
                ></span>
                <span
                    in:scale={{ duration: 280 }}
                    class="h-3 w-3 rounded-full bg-primary ready-dot ready-dot-2"
                ></span>
                <span
                    in:scale={{ duration: 320 }}
                    class="h-3 w-3 rounded-full bg-primary ready-dot ready-dot-3"
                ></span>
            </div>
        </div>
    </div>
</section>

<style>
    .ready-dot {
        animation: readyPulse 1.2s infinite ease-in-out;
    }

    .ready-dot-2 {
        animation-delay: 0.2s;
    }

    .ready-dot-3 {
        animation-delay: 0.4s;
    }

    @keyframes readyPulse {
        0%,
        100% {
            transform: scale(0.8);
            opacity: 0.45;
        }
        50% {
            transform: scale(1.15);
            opacity: 1;
        }
    }
</style>
