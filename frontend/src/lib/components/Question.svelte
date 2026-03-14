<script lang="ts">
    import { cn } from "../utils";
    import * as Card from "../../lib/components/ui/card";
    import { Progress } from "../../lib/components/ui/progress";
    import { untrack } from "svelte";

    let {
        visible,
        timeRemaining,
        timeMax,
    }: { visible: boolean; timeRemaining: number; timeMax: number } = $props();

    let counter = $state(0);
    $effect(() => {
        visible;
        untrack(() => (counter += 1));
    });
</script>

<div
    class={cn(
        "h-dvh flex flex-col justify-center items-center gap-5 w-full -z-50 question",
        counter > 1 && visible && "slide-in",
        counter > 1 && !visible && "slide-out",
        counter <= 1 && "hidden",
    )}
>
    <Card.Root class="w-4/5">
        <Card.Header>
            <Card.Title>Which is better?</Card.Title>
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
