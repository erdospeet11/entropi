import { retrieveCanon, type GameState, type GenreBrief } from '#lib/session.ts';
import { withEngine } from '#lib/webllm/engine.ts';
import { parseTurnReply, VISUAL_KEYS, type TurnPayload } from '#lib/webllm/reply.ts';

const OPENING_ACTION = 'Write the opening scene';

export type { TurnPayload };

export type TranscriptLine = {
	role: 'player' | 'narration';
	text: string;
};

const FAILED = 'The storyteller could not answer.';

export async function narrateTurn(
	state: GameState,
	action: string,
	history: TranscriptLine[],
	genre: GenreBrief
): Promise<TurnPayload> {
	return complete(state, genre, history, action, false);
}

export async function narrateOpening(state: GameState, genre: GenreBrief): Promise<TurnPayload> {
	const settings = genre.typical_settings.join('; ');
	const archetypes = genre.protagonist_archetypes.join('; ');
	const action = [
		'Write the opening scene. There is no player action yet.',
		`Use one of these settings: ${settings}.`,
		`The protagonist is one of: ${archetypes}.`
	].join(' ');
	return complete(state, genre, [], action, true);
}

const E2E_KEY = 'entropi-e2e';

function e2eReply(opening: boolean): TurnPayload | null {
	if (typeof localStorage === 'undefined' || localStorage.getItem(E2E_KEY) !== '1') {
		return null;
	}
	if (opening) {
		return {
			narration: 'A floorboard creaks in the empty house.',
			choices: ['Look around', 'Move on'],
			state_delta: {
				health: 0,
				hunger: 0,
				location: null,
				add_items: [],
				remove_items: []
			},
			visual_key: 'forest_clearing'
		};
	}
	return {
		narration: 'You look down the hallway. Dust shifts in the quiet room.',
		choices: ['Continue', 'Wait'],
		state_delta: {
			health: 0,
			hunger: 1,
			location: null,
			add_items: [],
			remove_items: []
		},
		visual_key: null
	};
}

async function complete(
	state: GameState,
	genre: GenreBrief,
	history: TranscriptLine[],
	action: string,
	opening: boolean
): Promise<TurnPayload> {
	const stub = e2eReply(opening);
	if (stub) return stub;
	try {
		const lookup = await retrieveCanon(
			genre.id,
			opening ? OPENING_ACTION : action,
			state.location
		);
		return await withEngine(async (engine) => {
			const messages = [
				{
					role: 'system' as const,
					content: instructions(state, genre, opening, lookup.prompt_lines)
				},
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

function instructions(
	state: GameState,
	genre: GenreBrief,
	opening: boolean,
	canonLines: string[]
): string {
	const carried = state.inventory.join(', ') || 'nothing';
	const pictures = VISUAL_KEYS.join(', ');
	const required = genre.required_elements.join('; ');
	const forbidden = genre.forbidden_elements.join('; ');
	const lines = [
		'You narrate a text adventure. Return only one JSON object, with no markdown and no other text.',
		'Keys, in this order: narration, choices, state_delta, visual_key.',
		'narration is two to four sentences that continue from the player.',
		'choices is an array of 2 or 3 short actions.',
		'state_delta is an object with health and hunger as integer changes, location as a new name or null, and add_items and remove_items as arrays of names.',
		'Use 0, null, and empty arrays when that part does not change.',
		`visual_key is one of ${pictures}, or null.`,
		`The player is at ${state.location}. Health ${state.health} of ${state.health_max}. Hunger ${state.hunger} of ${state.hunger_max}. Carrying ${carried}.`,
		'The narration may mention only changes that appear in state_delta. Do not mention health or hunger numbers.',
		`Genre: ${genre.name}.`,
		`tone_guidelines: ${genre.tone_guidelines}`,
		`required_elements: ${required}`,
		`forbidden_elements: ${forbidden}`,
		...canonLines
	];
	if (opening) {
		lines.push(
			`typical_settings: ${genre.typical_settings.join('; ')}`,
			`protagonist_archetypes: ${genre.protagonist_archetypes.join('; ')}`,
			'This is the opening scene. Place the story in one typical setting and use one protagonist archetype.'
		);
		lines[2] = 'narration is two to four sentences that open the story.';
	}
	return lines.join(' ');
}
