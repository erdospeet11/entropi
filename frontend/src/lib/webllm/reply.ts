export const VISUAL_KEYS = [
	'forest_clearing',
	'forest_path',
	'forest_night',
	'tavern_interior'
] as const;

export type StateDelta = {
	health: number;
	hunger: number;
	location: string | null;
	add_items: string[];
	remove_items: string[];
};

export type TurnPayload = {
	narration: string;
	choices: string[];
	state_delta: StateDelta;
	visual_key: string | null;
};

const PAYLOAD_KEYS = ['narration', 'choices', 'state_delta', 'visual_key'] as const;
const DELTA_KEYS = ['health', 'hunger', 'location', 'add_items', 'remove_items'] as const;

export function parseTurnReply(text: string): TurnPayload | null {
	const raw = jsonObject(text);
	if (raw === null) return null;
	try {
		return asPayload(JSON.parse(raw));
	} catch {
		return null;
	}
}

function jsonObject(text: string): string | null {
	const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
	const source = fenced?.[1] ?? text;
	const start = source.indexOf('{');
	if (start < 0) return null;
	let depth = 0;
	let inString = false;
	let escaped = false;
	for (let index = start; index < source.length; index += 1) {
		const char = source[index];
		if (inString) {
			if (escaped) escaped = false;
			else if (char === '\\') escaped = true;
			else if (char === '"') inString = false;
			continue;
		}
		if (char === '"') inString = true;
		else if (char === '{') depth += 1;
		else if (char === '}') {
			depth -= 1;
			if (depth === 0) return source.slice(start, index + 1);
		}
	}
	return null;
}

function asPayload(value: unknown): TurnPayload | null {
	if (!isRecord(value) || !sameKeys(value, PAYLOAD_KEYS)) return null;
	const narration = text(value.narration);
	const choices = texts(value.choices, 2, 3);
	const stateDelta = asDelta(value.state_delta);
	const visualKey = picture(value.visual_key);
	if (narration === null || choices === null || stateDelta === null || visualKey === undefined) {
		return null;
	}
	return {
		narration,
		choices,
		state_delta: stateDelta,
		visual_key: visualKey
	};
}

function asDelta(value: unknown): StateDelta | null {
	if (!isRecord(value) || !sameKeys(value, DELTA_KEYS)) return null;
	const location = place(value.location);
	const addItems = texts(value.add_items, 0, Number.POSITIVE_INFINITY);
	const removeItems = texts(value.remove_items, 0, Number.POSITIVE_INFINITY);
	if (!integer(value.health) || !integer(value.hunger) || location === undefined) return null;
	if (addItems === null || removeItems === null) return null;
	return {
		health: value.health,
		hunger: value.hunger,
		location,
		add_items: addItems,
		remove_items: removeItems
	};
}

function picture(value: unknown): string | null | undefined {
	if (value === null) return null;
	if (typeof value !== 'string') return undefined;
	const key = value.trim();
	if (key === '') return null;
	return (VISUAL_KEYS as readonly string[]).includes(key) ? key : null;
}

function place(value: unknown): string | null | undefined {
	if (value === null) return null;
	return text(value) ?? undefined;
}

function texts(value: unknown, min: number, max: number): string[] | null {
	if (!Array.isArray(value) || value.length < min || value.length > max) return null;
	const names: string[] = [];
	for (const item of value) {
		const name = text(item);
		if (name === null) return null;
		names.push(name);
	}
	return names;
}

function text(value: unknown): string | null {
	if (typeof value !== 'string') return null;
	const trimmed = value.trim();
	return trimmed ? trimmed : null;
}

function integer(value: unknown): value is number {
	return typeof value === 'number' && Number.isInteger(value);
}

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function sameKeys(value: Record<string, unknown>, keys: readonly string[]): boolean {
	const present = Object.keys(value);
	return present.length === keys.length && keys.every((key) => present.includes(key));
}
