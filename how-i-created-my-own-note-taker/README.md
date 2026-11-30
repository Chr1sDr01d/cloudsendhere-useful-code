# How I Created My Own Note Taker

[Read the article](https://cloudsendhere.com/#article-f6c39967-164b-4bec-bbb0-5f3d99ca6cf9).

This directory contains [`sw_to_obsidian.py`](./sw_to_obsidian.py), the script
from the article that watches Superwhisper recordings, asks a local Ollama
model to format each transcript, and writes the result to an Obsidian vault.

## Requirements

- macOS (the script is written for the author's Mac workflow)
- Python 3
- Superwhisper saving recordings as folders containing `meta.json`
- Ollama running locally with a model already downloaded
- An Obsidian vault

The script uses only the Python standard library; it has no Python package
dependencies. Transcripts are sent to the Ollama server configured in the
script. With its default `localhost` URL, that server is on the same Mac.

## Configure

Open `sw_to_obsidian.py` and update these settings near the top:

- `RECORDINGS`: the Superwhisper recordings folder
- `VAULT_DIR`: the `Courses` folder inside your Obsidian vault
- `MODEL`: a model available in your local Ollama installation
- `NUM_CTX`: the context size to request from Ollama
- `OLLAMA_URL`: the Ollama generate API URL

## Run

The script processes new recordings once and exits:

```sh
python3 sw_to_obsidian.py
```

Keep it running and append each recording to one course note:

```sh
python3 sw_to_obsidian.py --watch --course "Introduction to LLMs"
```

Run in watch mode with one note per recording:

```sh
python3 sw_to_obsidian.py --watch
```

On its first run, the script records existing Superwhisper folders as already
seen, so it only handles new recordings. Its processed-folder state is stored
at `~/.sw_to_obsidian_done.json`.
