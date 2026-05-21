#!/usr/bin/env python3

"""mini-agent: an AI coding agent in ~60 lines. No frameworks, no dependencies."""
import json, os, pathlib, re, subprocess, sys, time
from urllib.request import Request, urlopen
from urllib.error   import HTTPError, URLError

# load .env file if present
env_path = pathlib.Path(__file__).parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k,v = line.split("=", 1)
            os.environ.setdefault(k.strip(),v.strip().strip("\"'"))

MODEL = "anthropic/claude-sonnet-4.6"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.environ["OPENROUTER_API_KEY"]
MAX_OUTPUT  = 10_000  # max chars returned from a tool call
MAX_MESSAGES = 50     # sliding window: max messages kept (excluding system prompt)
MAX_RETRIES  = 3      # number of API retry attempts on transient errors

SYSTEM = "You are a coding agent. Use your tools to explore and modify the codebase. Be concise."

def tool(name, desc, props, req=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": req or list(props)}}}

TOOLS = [
    tool("bash", "Run a shell command and return output", {"command": {"type": "string"}}),
]

DESTRUCTIVE = re.compile(
    r"\brm\b|\bmv\b|\bdd\b|\bchmod\b|\bchown\b|\btruncate\b"
    r"|\bshred\b|\bmkfs\b|\bwipefs\b|>[^>]|\bsudo\b"
)

def is_destructive(command):
    return bool(DESTRUCTIVE.search(command))

def run_tool(name, args):
    try:
        if name=="bash":
            if is_destructive(args["command"]):
                print(f"\n\033[31m[!] Destructive command detected:\033[0m {args['command']}")
                if input("    Allow? [y/N] ").strip().lower() != "y":
                    return "User rejected the command."
            r = subprocess.run(args["command"], shell=True, capture_output=True, text=True, timeout=30)
            out = (r.stdout + r.stderr).strip() or "(no output)"
            if len(out) > MAX_OUTPUT:
                out = f"[...truncated, showing last {MAX_OUTPUT} of {len(out)} chars...]\n" + out[-MAX_OUTPUT:]
            return out
    except Exception as e:
        return f"Error: {e}"


def trim_messages(messages):
    """Keep the system prompt + the most recent MAX_MESSAGES messages."""
    system = [m for m in messages if m["role"] == "system"]
    rest   = [m for m in messages if m["role"] != "system"]
    if len(rest) > MAX_MESSAGES:
        rest = rest[-MAX_MESSAGES:]
    return system + rest

def call_model(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "tools": TOOLS, "stream": True}).encode()
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = urlopen(Request(API_URL, data=body, headers=headers))
            return _read_stream(response)
        except HTTPError as e:
            err = f"HTTP {e.code}: {e.reason}"
            if e.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"\n\033[31m[API error: {err}, retrying in {wait}s...]\033[0m")
                time.sleep(wait)
            else:
                raise RuntimeError(f"API error: {err}") from e
        except URLError as e:
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"\n\033[31m[Network error: {e.reason}, retrying in {wait}s...]\033[0m")
                time.sleep(wait)
            else:
                raise RuntimeError(f"Network error: {e.reason}") from e

def _read_stream(response):
    """Consume an SSE stream, print content tokens live, return a message dict."""
    content_parts = []
    tool_calls_map = {}  # index -> {id, name, arguments}
    printed_newline = False

    for raw in response:
        line = raw.decode().strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        delta = json.loads(data)["choices"][0].get("delta", {})

        # Stream content tokens to stdout
        if token := delta.get("content"):
            if not printed_newline:
                print()  # leading newline before first token
                printed_newline = True
            print(token, end="", flush=True)
            content_parts.append(token)

        # Accumulate streamed tool call chunks
        for tc in delta.get("tool_calls", []):
            i = tc["index"]
            if i not in tool_calls_map:
                tool_calls_map[i] = {"id": tc.get("id",""), "type": "function",
                                     "function": {"name": "", "arguments": ""}}
            if fn := tc.get("function", {}):
                tool_calls_map[i]["function"]["name"]      += fn.get("name", "")
                tool_calls_map[i]["function"]["arguments"] += fn.get("arguments", "")

    if printed_newline:
        print()  # trailing newline after streamed content

    message = {"role": "assistant", "content": "".join(content_parts) or None}
    if tool_calls_map:
        message["tool_calls"] = [tool_calls_map[i] for i in sorted(tool_calls_map)]
    return message

def main():
    messages=[{"role": "system", "content": SYSTEM}]
    while True:
        try:
            prompt = input("\033[36m>\033[0m ")
        except (KeyboardInterrupt, EOFError):
            print(); break
        if not prompt.strip():
            continue
        messages.append({"role": "user", "content": prompt})
        while True:
            reply = call_model(trim_messages(messages))
            messages.append(reply)
            if not reply.get("tool_calls"):
                print()  # blank line after streamed response
                break
            for tc in reply["tool_calls"]:
                name = tc["function"]["name"]
                args = json.loads(tc["function"]["arguments"])
                short_args = ", ".join(f"{k}={repr(v)[:50]}" for k,v in args.items())
                print(f"    \033[33m    {name}\033[0m({short_args})")
                result=run_tool(name, args)
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": result})

if __name__ == "__main__":
    main()
