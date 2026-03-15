<script lang="ts">
    import * as Card from "../../lib/components/ui/card";
    import { Progress } from "../../lib/components/ui/progress";
    import { fly } from "svelte/transition";
    import { cubicInOut } from "svelte/easing";

    let {
        timeRemaining,
        timeMax,
        question,
        reveal,
    }: {
        timeRemaining: number;
        timeMax: number;
        question: QuestionPayload;
        reveal?: RevealPayload;
    } = $props();

    const sliderMidpoint = (q: SliderQuestion) => (q.min + q.max) / 2;

    const choiceClass = (index: number) => {
        if (question.kind !== "multiple_choice")
            return "border-2 rounded flex gap-2 items-center";
        if (!reveal || reveal.kind !== "multiple_choice") {
            return "border-2 rounded flex gap-2 items-center";
        }

        if (index === reveal.correct_index) {
            return "border-2 border-green-600 bg-green-100 text-green-900 rounded flex gap-2 items-center";
        }

        return "border-2 border-red-600 bg-red-100 text-red-900 rounded flex gap-2 items-center";
    };

    const sliderValue = (q: SliderQuestion) => {
        if (reveal && reveal.kind === "slider") {
            return reveal.correct_value;
        }
        return sliderMidpoint(q);
    };
</script>

<div
    transition:fly={{ x: -1000, duration: 700, easing: cubicInOut }}
    class="h-dvh flex flex-col justify-center items-center gap-5 w-full -z-50 question"
>
    <Card.Root class="w-4/5">
        <Card.Header>
            <Card.Title>{question.text}</Card.Title>
        </Card.Header>
        {#if question.kind === "multiple_choice"}
            <Card.Content class="grid grid-cols-1 md:grid-cols-2 gap-3">
                {#each question.choices as choice, i}
                    <div class={choiceClass(i)}>
                        <svg
                            class="h-12 p-1"
                            viewBox="0 0 100 100"
                            fill="none"
                            xmlns="http://www.w3.org/2000/svg"
                        >
                            <circle
                                cx="25"
                                cy="25"
                                r="20"
                                stroke="#f00"
                                fill={i == 0 ? "#f00" : "#0000"}
                            />
                            <circle
                                cx="75"
                                cy="25"
                                r="20"
                                stroke="#000"
                                fill={i == 1 ? "#000" : "#0000"}
                            />
                            <circle
                                cx="25"
                                cy="75"
                                r="20"
                                stroke="#000"
                                fill={i == 2 ? "#000" : "#0000"}
                            />
                            <circle
                                cx="75"
                                cy="75"
                                r="20"
                                stroke="#f00"
                                fill={i == 3 ? "#f00" : "#0000"}
                            />
                        </svg>
                        <span
                            class="font-bold inline-flex items-center gap-1 m-3"
                        >
                            {choice}</span
                        >
                    </div>
                {/each}
            </Card.Content>
        {:else}
            <Card.Content class="flex flex-col gap-4">
                <div class="text-sm opacity-80">
                    {#if reveal && reveal.kind === "slider"}
                        Correct value:
                        <strong
                            >{reveal.correct_value.toFixed(1)}
                            {question.unit}</strong
                        >
                    {:else}
                        Use the radial slider on your controller to choose a
                        value between
                        <strong
                            >{question.min.toFixed(1)} {question.unit}</strong
                        >
                        and
                        <strong
                            >{question.max.toFixed(1)} {question.unit}</strong
                        >.
                    {/if}
                </div>

                <div class="border-2 rounded-xl p-4">
                    <div class="flex justify-between text-sm mb-2">
                        <span>{question.min.toFixed(1)} {question.unit}</span>
                        <span>
                            {#if reveal && reveal.kind === "slider"}
                                correct: {sliderValue(question).toFixed(1)}
                                {question.unit}
                            {:else}
                                mid: {sliderMidpoint(question).toFixed(1)}
                                {question.unit}
                            {/if}
                        </span>
                        <span>{question.max.toFixed(1)} {question.unit}</span>
                    </div>
                    <input
                        type="range"
                        min={question.min}
                        max={question.max}
                        step={question.step}
                        value={sliderValue(question)}
                        disabled
                        class="w-full"
                    />
                </div>
            </Card.Content>
        {/if}
    </Card.Root>

    <Progress value={timeRemaining} max={timeMax} class="w-3/5" />
</div>
