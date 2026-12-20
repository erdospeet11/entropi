import { listGenres } from '#lib/session.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ fetch }) => {
	try {
		const genres = await listGenres(fetch);
		return {
			genres,
			loadError: ''
		};
	} catch (error) {
		return {
			genres: [],
			loadError: error instanceof Error ? error.message : 'Could not load genres.'
		};
	}
};
