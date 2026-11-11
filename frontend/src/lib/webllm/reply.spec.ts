import { expect, it } from 'vitest';
import { parseTurnReply } from './reply';

const payload = {
	narration: 'You kneel by the ferns and find a handful of bitter berries.',
	choices: ['Eat the berries', 'Pocket the berries'],
	state_delta: {
		health: 0,
		hunger: -1,
		location: null,
		add_items: ['Bitter berries'],
		remove_items: []
	},
	visual_key: 'forest_clearing'
};

it('reads a turn payload', () => {
	expect(parseTurnReply(JSON.stringify(payload))).toEqual(payload);
});

it('reads a payload wrapped in prose or a fence', () => {
	const fenced = '```json\n' + JSON.stringify(payload) + '\n```';
	const surrounded = `Here is the turn.\n${JSON.stringify(payload)}\nDone.`;

	expect(parseTurnReply(fenced)).toEqual(payload);
	expect(parseTurnReply(surrounded)).toEqual(payload);
});

it('trims text and drops an unknown picture key', () => {
	const told = parseTurnReply(
		JSON.stringify({
			...payload,
			narration: '  You find berries.  ',
			choices: [' Eat them ', ' Leave them '],
			visual_key: 'not_a_place'
		})
	);

	expect(told?.narration).toBe('You find berries.');
	expect(told?.choices).toEqual(['Eat them', 'Leave them']);
	expect(told?.visual_key).toBeNull();
});

it('rejects a reply that is not the contract', () => {
	expect(parseTurnReply('')).toBeNull();
	expect(parseTurnReply('You find berries.')).toBeNull();
	expect(parseTurnReply('{')).toBeNull();
	expect(parseTurnReply(JSON.stringify({ ...payload, note: 'extra' }))).toBeNull();
	expect(parseTurnReply(JSON.stringify({ ...payload, narration: '   ' }))).toBeNull();
	expect(parseTurnReply(JSON.stringify({ ...payload, choices: ['Wait'] }))).toBeNull();
	expect(
		parseTurnReply(
			JSON.stringify({
				...payload,
				choices: ['North', 'South', 'East', 'West']
			})
		)
	).toBeNull();
	expect(
		parseTurnReply(
			JSON.stringify({
				...payload,
				state_delta: { ...payload.state_delta, health: 1.5 }
			})
		)
	).toBeNull();
	expect(
		parseTurnReply(
			JSON.stringify({
				...payload,
				state_delta: { ...payload.state_delta, location: '   ' }
			})
		)
	).toBeNull();
	expect(
		parseTurnReply(
			JSON.stringify({
				...payload,
				state_delta: { ...payload.state_delta, add_items: [''] }
			})
		)
	).toBeNull();
});
