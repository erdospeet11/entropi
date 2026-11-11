import type { GameState } from '#lib/session.ts';
import { withEngine } from '#lib/webllm/engine.ts';
import { parseTurnReply, VISUAL_KEYS, type TurnPayload } from '#lib/webllm/reply.ts';

export type { TurnPayload };

export type TranscriptLine = {
	role: 'player' | 'narration';
	text: string;
};

const FAILED = 'The storyteller could not answer.';

export async function narrateTurn(
	state: GameState,
	action: string,
	history: TranscriptLine[]
): Promise<TurnPayload> {
	try {
		return await withEngine(async (engine) => {
			const messages = [
				{ role: 'system' as const, content: instructions(state) },
				...history.slice(-6).map((line) => ({
					role: line.role === 'player' ? ('user' as const) : ('assistant' as const),
					content: line.text
				})),
				{ role: 'user' as const, content: action }
			];
			for (let attempt = 0; attempt < 2; attempt += 1) {
				await engine.resetChat();
				const reply = await engine.chat.completions.create({
					messages,
					temperature: 0.4,
					max_tokens: 220
				});
				const text = reply.choices[0]?.message.content ?? '';
				console.debug(text);
				const parsed = parseTurnReply(text);
				if (parsed) return parsed;
			}
			throw new Error(FAILED);
		});
	} catch (error) {
		if (error instanceof Error && error.message === FAILED) throw error;
		throw new Error(FAILED);
	}
}

function instructions(state: GameState): string {
	const carried = state.inventory.join(', ') || 'nothing';
	const pictures = VISUAL_KEYS.join(', ');
	return [
		'You narrate a text adventure. Return only one JSON object, with no markdown and no other text.',
		'Keys, in this order: narration, choices, state_delta, visual_key.',
		'narration is two to four sentences that continue from the player.',
		'choices is an array of 2 or 3 short actions.',
		'state_delta is an object with health and hunger as integer changes, location as a new name or null, and add_items and remove_items as arrays of names.',
		'Use 0, null, and empty arrays when that part does not change.',
		`visual_key is one of ${pictures}, or null.`,
		`The player is at ${state.location}. Health ${state.health} of ${state.health_max}. Hunger ${state.hunger} of ${state.hunger_max}. Carrying ${carried}.`,
		'The narration may mention only changes that appear in state_delta. Do not mention health or hunger numbers.'
	].join(' ');
}
