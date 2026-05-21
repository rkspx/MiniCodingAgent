# 🤖 mini-agent

A minimal AI coding agent in a single Python file (~150 lines). No frameworks, no third-party dependencies — just the standard library and an [OpenRouter](https://openrouter.ai) API key.

---

## Features

- 🐚 **Bash tool** — the agent can run shell commands to explore and modify your codebase
- 🔴 **Destructive command guard** — prompts for confirmation before running dangerous commands (e.g. `rm`, `mv`, `sudo`, redirects, etc.)
- 🌊 **Streaming output** — model responses are printed token-by-token for a live feel
- 🔁 **Exponential backoff retries** — automatically retries on transient API/network errors
- 🪟 **Sliding window context** — trims old messages to prevent unbounded context growth
- ✂️ **Tool output truncation** — caps tool output at 10,000 characters to protect the context window

---

## Requirements

- Python 3.8+
- An [OpenRouter](https://openrouter.ai) API key

No `pip install` needed — everything uses the Python standard library.

---

## Setup

1. **Clone the repo:**
   ```bash
   git clone <your-repo-url>
   cd mini-agent
   ```

2. **Configure your API key:**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and replace the placeholder with your actual key:
   ```
   OPENROUTER_API_KEY=your-api-key-here
   ```

3. **Run the agent:**
   ```bash
   python agent.py
   ```

---

## Usage

Once running, type your prompt at the `>` prompt:

```
> what files are in this project?
> refactor the run_tool function to support a timeout argument
> add error handling to the main loop
```

The agent will reason about your request, run shell commands as needed, and stream its response live.

To exit, press `Ctrl+C` or `Ctrl+D`.

---

## Configuration

You can tweak these constants at the top of `agent.py`:

| Constant | Default | Description |
|---|---|---|
| `MODEL` | `anthropic/claude-sonnet-4.6` | The model to use via OpenRouter |
| `MAX_OUTPUT` | `10,000` | Max characters returned from a tool call |
| `MAX_MESSAGES` | `50` | Max messages kept in context (sliding window) |
| `MAX_RETRIES` | `3` | Number of retry attempts on transient API errors |

---

## Safety

Before executing any shell command that matches a destructive pattern, the agent will pause and ask for confirmation:

```
[!] Destructive command detected: rm -rf ./build
    Allow? [y/N]
```

Detected patterns include: `rm`, `mv`, `dd`, `chmod`, `chown`, `truncate`, `shred`, `mkfs`, `wipefs`, `sudo`, and output redirects (`>`).

---

## Project Structure

```
mini-agent/
├── agent.py        # The entire agent — single file
├── .env            # Your local API key (git-ignored)
├── .env.example    # Template for environment variables
└── .gitignore      # Ignores .env, caches, venvs, etc.
```

---

## Vibe coding disclaimer
I wrote the code myself manually at first, using common examples found on the Internet, then I used this to improve its own code over time. The main purpose of this project is to educate myself about LLM Agents. I don't claim to own any of these code, use anything on this repository at your own risk.

## License

MIT
