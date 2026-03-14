<script lang="ts">
    import * as Card from "../../lib/components/ui/card";
    import { Progress } from "../../lib/components/ui/progress";
    import { fly } from "svelte/transition";
    import { cubicInOut } from "svelte/easing";

    let {
        timeRemaining,
        timeMax,
        question,
    }: { timeRemaining: number; timeMax: number; question: string } = $props();
</script>

<div
    transition:fly={{ x: -1000, duration: 700, easing: cubicInOut }}
    class="h-dvh flex flex-col justify-center items-center gap-5 w-full -z-50 question"
>
    <Card.Root class="w-4/5">
        <Card.Header>
            <Card.Title>{question}</Card.Title>
        </Card.Header>
        <Card.Content class="grid grid-cols-2 gap-3">
            <div class="border-2 p-3 rounded">Option A</div>
            <div class="border-2 p-3 rounded">Option B</div>
            <div class="border-2 p-3 rounded">Option C</div>
            <div class="border-2 p-3 rounded">Option D</div>
        </Card.Content>
    </Card.Root>

    <Progress value={timeRemaining} max={timeMax} class="w-3/5" />
</div>
