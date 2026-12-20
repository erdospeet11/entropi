import type { TurnPayload } from '#lib/webllm/reply.ts';

export type { TurnPayload };

export type GameState = {
	name: string;
	health: number;
	health_max: number;
	hunger: number;
	hunger_max: number;
	location: string;
	inventory: string[];
	timeline: string[];
	visual_key: string | null;
};

export type GenreBrief = {
	id: string;
	name: string;
	tone_guidelines: string;
	required_elements: string[];
	forbidden_elements: string[];
	typical_settings: string[];
	protagonist_archetypes: string[];
};

export type CanonHit = {
	id: string;
	genre: string;
	kind: string;
	name: string;
	text: string;
};

export type CanonLookup = {
	hits: CanonHit[];
	canon_ids: string[];
	prompt_lines: string[];
};

const API_URL = 'http://127.0.0.1:8000';

export type TurnView = {
	narration: string;
	choices: string[];
	state: GameState;
};

export type StartedGame = TurnView & {
	id: string;
	genre: string | null;
	brief: GenreBrief | null;
};

type TurnBody = {
	payload: { narration: string; choices: string[] };
	state: GameState;
};

type StartBody = TurnBody & {
	id: string;
	genre?: string | null;
	brief?: GenreBrief | null;
};

export function seedState(brief: GenreBrief): GameState {
	return {
		name: 'Wanderer',
		health: 10,
		health_max: 10,
		hunger: 3,
		hunger_max: 10,
		location: brief.typical_settings[0] ?? 'Forest clearing',
		inventory: ['Rusty sword', 'Heal potion'],
		timeline: [],
		visual_key: 'forest_clearing'
	};
}

export async function retrieveCanon(
	genre: string,
	action: string,
	location: string
): Promise<CanonLookup> {
	let response: Response;
	try {
		response = await fetch(`${API_URL}/canon/retrieve`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ genre, action, location })
		});
	} catch {
		throw new Error('Could not look up canon.');
	}
	if (!response.ok) {
		throw new Error('Could not look up canon.');
	}
	return (await response.json()) as CanonLookup;
}

export async function listGenres(fetch: typeof globalThis.fetch): Promise<GenreBrief[]> {
	let response: Response;
	try {
		response = await fetch(`${API_URL}/genres`);
	} catch {
		throw new Error('Could not load genres.');
	}
	if (!response.ok) {
		throw new Error('Could not load genres.');
	}
	return (await response.json()) as GenreBrief[];
}

export async function startGame(
	fetch: typeof globalThis.fetch,
	genre: string,
	payload?: TurnPayload
): Promise<StartedGame> {
	let response: Response;
	try {
		response = await fetch(`${API_URL}/sessions`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(payload ? { genre, payload } : { genre })
		});
	} catch {
		throw new Error('Could not start a game.');
	}
	if (!response.ok) {
		throw new Error('Could not start a game.');
	}
	const body = (await response.json()) as StartBody;
	return {
		id: body.id,
		genre: body.genre ?? genre,
		brief: body.brief ?? null,
		...viewFrom(body)
	};
}

async function turnError(response: Response): Promise<string> {
	try {
		const body = (await response.json()) as { detail?: unknown };
		if (typeof body.detail === 'string' && body.detail.trim()) {
			return body.detail.trim();
		}
	} catch {
		// The failure body was not JSON.
	}
	return 'Could not take a turn.';
}

function viewFrom(body: TurnBody): TurnView {
	return {
		narration: body.payload.narration,
		choices: body.payload.choices,
		state: body.state
	};
}

export async function takeTurn(
	fetch: typeof globalThis.fetch,
	id: string,
	action: { text: string; payload: TurnPayload } | { choice: number; payload: TurnPayload }
): Promise<TurnView> {
	let response: Response;
	try {
		response = await fetch(`${API_URL}/sessions/${id}/turns`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(action)
		});
	} catch {
		throw new Error('Could not take a turn.');
	}
	if (!response.ok) {
		throw new Error(await turnError(response));
	}
	const body = (await response.json()) as TurnBody;
	return viewFrom(body);
}
