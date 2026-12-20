<script lang="ts">
	import { seedState, startGame, takeTurn, type GameState, type GenreBrief } from '#lib/session.ts';
	import { narrateOpening, narrateTurn } from '#lib/webllm/narrate.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	type TranscriptLine = {
		role: 'player' | 'narration';
		text: string;
	};

	let sessionId: string | null = $state(null);
	let genre: GenreBrief | null = $state(null);
	let game: GameState | null = $state(null);
	let messages: TranscriptLine[] = $state([]);
	let choices: string[] = $state([]);
	let line = $state('');
	let sending = $state(false);
	let turnError = $state('');
	let thread: HTMLElement | null = $state(null);
	const picking = $derived(!sessionId);
	const locked = $derived(sending || picking);

	$effect(() => {
		messages;
		turnError;
		thread?.scrollTo({ top: thread.scrollHeight });
	});

	async function begin(brief: GenreBrief) {
		if (sending) return;
		sending = true;
		turnError = '';
		genre = brief;
		game = seedState(brief);
		messages = [];
		choices = [];
		line = '';
		try {
			let payload;
			try {
				payload = await narrateOpening(game, brief);
			} catch {
				payload = undefined;
			}
			const started = await startGame(fetch, brief.id, payload);
			sessionId = started.id;
			genre = started.brief ?? brief;
			game = started.state;
			choices = started.choices;
			messages = [{ role: 'narration', text: started.narration }];
		} catch (error) {
			sessionId = null;
			game = null;
			genre = null;
			messages = [];
			choices = [];
			turnError = error instanceof Error ? error.message : 'Could not start a game.';
		} finally {
			sending = false;
		}
	}

	function changeGenre() {
		if (sending) return;
		sessionId = null;
		genre = null;
		game = null;
		messages = [];
		choices = [];
		line = '';
		turnError = '';
	}

	async function play(action: { text: string } | { choice: number }) {
		if (sending || !sessionId || !game || !genre) return;
		const said = 'choice' in action ? (choices[action.choice] ?? '') : action.text.trim();
		if (!said) return;
		const prior = messages;
		const priorChoices = choices;
		messages = [...messages, { role: 'player', text: said }];
		sending = true;
		turnError = '';
		try {
			const payload = await narrateTurn(game, said, prior, genre);
			const turn = await takeTurn(
				fetch,
				sessionId,
				'choice' in action ? { choice: action.choice, payload } : { text: said, payload }
			);
			game = turn.state;
			choices = turn.choices;
			messages = [...messages, { role: 'narration', text: turn.narration }];
			line = '';
		} catch (error) {
			messages = prior;
			choices = priorChoices;
			turnError = error instanceof Error ? error.message : 'Could not take a turn.';
		} finally {
			sending = false;
		}
	}

	function send(raw: string) {
		void play({ text: raw });
	}

	function choose(index: number) {
		void play({ choice: index });
	}

	function onKeydown(event: KeyboardEvent) {
		if (event.key !== 'Enter') return;
		event.preventDefault();
		const field = event.currentTarget;
		if (field instanceof HTMLInputElement) void send(field.value);
	}

	function submit(event: SubmitEvent) {
		event.preventDefault();
		const form = event.currentTarget;
		if (!(form instanceof HTMLFormElement)) return;
		const field = form.elements.namedItem('line');
		void send(field instanceof HTMLInputElement ? field.value : line);
	}
</script>

<div class="grid h-screen min-h-0 grid-cols-[16rem_minmax(0,1fr)_16rem]">
	<aside class="min-h-0 overflow-y-auto p-4">
		<h2>Player</h2>
		{#if game}
			<p>Name: {game.name}</p>
			<p>Health: {game.health} / {game.health_max}</p>
			<p>Hunger: {game.hunger} / {game.hunger_max}</p>
			<p>Location: {game.location}</p>
			{#if genre}
				<p>Genre: {genre.name}</p>
			{/if}

			<h2>Inventory</h2>
			{#each game.inventory as item, index (index)}
				<p>{item}</p>
			{/each}

			{#if sessionId}
				<p>
					<button class="svelte-button" type="button" disabled={sending} onclick={changeGenre}>
						Change genre
					</button>
				</p>
			{/if}
		{:else if data.loadError}
			<p>{data.loadError}</p>
		{:else}
			<p>Pick a genre to begin.</p>
		{/if}
	</aside>

	<main class="flex min-h-0 flex-col border-x border-black">
		{#if picking}
			<div class="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4">
				<h2>Choose a genre</h2>
				<p>The first scene starts after you pick one. Changing genre later starts a new session.</p>
				{#if data.loadError}
					<p>{data.loadError}</p>
				{:else}
					<div class="flex flex-wrap gap-2">
						{#each data.genres as brief (brief.id)}
							<button
								class="svelte-button"
								type="button"
								disabled={sending}
								onclick={() => begin(brief)}
							>
								{brief.name}
							</button>
						{/each}
					</div>
				{/if}
				{#if sending}
					<p>Opening the story…</p>
				{/if}
				{#if turnError}
					<p>{turnError}</p>
				{/if}
			</div>
		{:else}
			<div class="thread" bind:this={thread}>
				{#each messages as message, index (index)}
					{#if message.role === 'player'}
						<p class="player-line">{message.text}</p>
					{:else}
						<p class="narration-line">{message.text}</p>
					{/if}
				{/each}
				{#if sending}
					<p class="narration-line">Answering…</p>
				{/if}
				{#if turnError}
					<p class="text-center">{turnError}</p>
				{/if}
			</div>

			{#if choices.length}
				<div class="flex flex-wrap gap-2 border-t border-black p-4">
					{#each choices as choice, index (index)}
						<button
							class="svelte-button"
							type="button"
							disabled={locked}
							onclick={() => choose(index)}
						>
							{choice}
						</button>
					{/each}
				</div>
			{/if}

			<form class="flex items-end gap-2 border-t border-black p-4" onsubmit={submit}>
				<input
					class="h-24 min-w-0 flex-1"
					name="line"
					type="text"
					bind:value={line}
					disabled={locked}
					onkeydown={onKeydown}
				/>
				<button class="svelte-button h-10" type="submit" disabled={locked}>button</button>
			</form>
		{/if}
	</main>

	<aside class="min-h-0 overflow-y-auto p-4">
		<h2>Timeline</h2>
		{#if game}
			<ul>
				{#each game.timeline as entry, index (index)}
					<li>{entry}</li>
				{/each}
			</ul>
		{/if}
	</aside>
</div>

<style>
	.thread {
		display: flex;
		min-height: 0;
		flex: 1;
		flex-direction: column;
		gap: 1rem;
		overflow-y: auto;
		padding: 1rem;
	}

	.player-line {
		align-self: flex-end;
		max-width: 70%;
		border: 1px solid black;
		border-radius: 1.25rem;
		background: #f3f3f3;
		padding: 0.5rem 1rem;
	}

	.narration-line {
		align-self: center;
		width: min(100%, 40rem);
		border: 1px solid black;
		padding: 0.75rem 1rem;
	}

	.svelte-button {
		border: 1px solid black;
		border-radius: 4px;
		padding: 4px 8px;
	}
</style>
