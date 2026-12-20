import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import retrieval
import sessions
from app import app
from retrieval import TOP_K, load_canon_entries, retrieve
from sessions import OPENING_ACTION, turn_prompt


class RetrievalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        retrieval.configure_store(Path(self._tmpdir.name))
        sessions.SESSIONS.clear()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        retrieval.configure_store()
        self._tmpdir.cleanup()

    def test_each_genre_file_has_places_factions_and_rules(self) -> None:
        entries = load_canon_entries()
        by_genre: dict[str, set[str]] = {}
        for entry in entries:
            by_genre.setdefault(entry.genre, set()).add(entry.kind)
            self.assertTrue(entry.id.startswith(f"{entry.genre}."))

        genre_files = {path.stem for path in sessions.GENRE_DIR.glob("*.json")}
        self.assertEqual(set(by_genre), genre_files)
        for genre, kinds in by_genre.items():
            self.assertEqual(kinds, {"place", "faction", "rule"}, genre)

    def test_same_query_returns_the_same_rows(self) -> None:
        first = retrieve("Look around Hollow House", "Hollow House", "horror")
        second = retrieve("Look around Hollow House", "Hollow House", "horror")

        self.assertEqual([hit.id for hit in first], [hit.id for hit in second])
        self.assertEqual([hit.text for hit in first], [hit.text for hit in second])
        self.assertEqual(len(first), TOP_K)
        self.assertTrue(all(hit.genre == "horror" for hit in first))
        self.assertTrue(all(hit.id.startswith("horror.") for hit in first))

    def test_retrieve_returns_stable_ids_for_the_named_place(self) -> None:
        hits = retrieve("search the stacks", "Kepler Dock", "scifi")

        self.assertEqual(len(hits), TOP_K)
        self.assertIn("scifi.place.kepler_dock", [hit.id for hit in hits])
        again = retrieve("search the stacks", "Kepler Dock", "scifi")
        self.assertEqual([hit.id for hit in hits], [hit.id for hit in again])

    def test_turn_prompt_gets_only_the_top_hits(self) -> None:
        hits = retrieve(OPENING_ACTION, "Isolated houses, hospitals, forests, small towns", "horror")
        brief = sessions.genre_brief("horror")
        state = sessions.starting_state(brief)
        prompt = turn_prompt(state, OPENING_ACTION, brief, hits, opening=True)
        all_ids = [entry.id for entry in load_canon_entries() if entry.genre == "horror"]

        self.assertEqual(len(hits), TOP_K)
        for hit in hits:
            self.assertIn(hit.id, prompt)
            self.assertIn(hit.text, prompt)
        for canon_id in all_ids:
            if canon_id not in {hit.id for hit in hits}:
                self.assertNotIn(canon_id, prompt)

    def test_genre_session_records_canon_ids_on_the_payload(self) -> None:
        started = self.client.post("/sessions", json={"genre": "horror"})
        self.assertEqual(started.status_code, 201)
        opening = started.json()
        expected = retrieve(
            OPENING_ACTION,
            sessions.starting_state(sessions.genre_brief("horror")).location,
            "horror",
        )
        self.assertEqual(opening["payload"]["canon_ids"], [hit.id for hit in expected])
        self.assertEqual(len(opening["payload"]["canon_ids"]), TOP_K)
        for hit in expected:
            self.assertIn(hit.id, opening["prompt"])

        turn = self.client.post(
            f"/sessions/{opening['id']}/turns",
            json={"text": "Open the cellar door"},
        )
        self.assertEqual(turn.status_code, 200)
        body = turn.json()
        expected_turn = retrieve("Open the cellar door", opening["state"]["location"], "horror")
        self.assertEqual(body["payload"]["canon_ids"], [hit.id for hit in expected_turn])
        for hit in expected_turn:
            self.assertIn(hit.id, body["prompt"])

    def test_retrieve_route_returns_the_same_ids(self) -> None:
        payload = {
            "action": "Ask the watch",
            "location": "Mere Chapel",
            "genre": "horror",
        }
        first = self.client.post("/canon/retrieve", json=payload)
        second = self.client.post("/canon/retrieve", json=payload)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["canon_ids"], second.json()["canon_ids"])
        self.assertEqual(len(first.json()["hits"]), TOP_K)
        self.assertEqual(first.json()["canon_ids"], [hit["id"] for hit in first.json()["hits"]])


if __name__ == "__main__":
    unittest.main()
