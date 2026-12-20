# Remaining

Checked against `TODO.md` and the repo. Playable turns, the JSON contract, genre prompts, ChromaDB canon, tests, Docker, and Terraform are already in place. FastAPI stays the orchestrator. These are the items still needed.

## Visuals

The allowlist and the prompt already name `forest_clearing`, `forest_path`, `forest_night`, and `tavern_interior`. The page does not draw them.

- [ ] Add an asset for each `visual_key` and swap the center-column background when the key changes. An unknown key leaves the current picture in place.
- [ ] Add a theme per genre: palette and type style on the page shell
- [ ] Add overlay shaders that themes can turn on: scanlines, film grain, vignette
- [ ] Keep the story text readable on top of the background and the overlays

## Backend session restore

- [ ] `GET /sessions/{id}` returns the current state for a refresh

## Server inference

llama.cpp is already the runner in the Dockerfile. The turn still comes from the browser model, and `models/` has no GGUF.

- [ ] Put a 1B–3B instruct GGUF at `models/model.gguf`. Weights stay out of git and out of the image.
- [ ] Serve llama.cpp beside the API and have the turn route call it with the assembled prompt and the JSON contract
- [ ] Keep a low max token count and stop at the end of the JSON object. The grammar file is already in the repo.
- [ ] Time a turn locally and record it. The target is a reply the page can show without a long wait

## Fine-tune and LoRA

- [ ] Build a dataset of turns: genre, state summary, recent narration, player action, canon snippets, and a gold JSON reply
- [ ] Cover every genre file, including short actions and actions that must not change state
- [ ] Fine-tune the base model for that contract and for staying inside a small token budget
- [ ] Score held-out turns on: valid JSON, delta matches the narration, required genre elements present, forbidden elements absent
- [ ] Train one LoRA per genre for tone, and load the matching adapter when the session genre is set
- [ ] Ship the base weights and the adapters beside the GGUF. They do not belong in git

## CI

- [x] GitHub Actions workflow on push: frontend check, frontend unit tests, and backend tests
