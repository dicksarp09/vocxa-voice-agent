<a href="https://livekit.io/">
  <img src="./.github/assets/livekit-mark.png" alt="LiveKit logo" width="100" height="100">
</a>

# Gert_ti Collection Voice Agent

A LiveKit voice agent for a retail shop owner selling bags, shoes, and wears.

This version of the starter is customized for Gert_ti Collection and uses official LiveKit Python plugins for the provider stack you requested:

- Cartesia for STT via `livekit.plugins.cartesia`
- Groq for LLM via `livekit.plugins.groq`
- Deepgram for TTS via `livekit.plugins.deepgram`
- Silero VAD and the LiveKit multilingual turn detector
- LiveKit Cloud background noise cancellation via AI Coustics

The agent welcomes callers with:

Welcome to Gert_ti collection. We sell bags and shoes. How may I help you?

It also grounds responses to these approved price bands:

- Shoes: 50 cedis to 300 cedis
- Bags: 20 cedis to 200 cedis
- Wears: pricing depends on the selected style

## Google Sheets logging

The agent can now log customer requests to Google Sheets so the owner can review:

- who made the request
- the type of request
- the product category
- whether the call was answered successfully or needs follow-up

Each appended row includes:

- timestamp
- shop name
- caller name
- caller reference
- request type
- product category
- request summary
- follow-up needed
- call status

This starter app is compatible with any [custom web/mobile frontend](https://docs.livekit.io/frontends/) or [telephony](https://docs.livekit.io/telephony/).

## Using coding agents

This project is designed to work with coding agents like [Claude Code](https://claude.com/product/claude-code), [Cursor](https://www.cursor.com/), and [Codex](https://openai.com/codex/).

For your convenience, LiveKit offers both a CLI and an [MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp/) that can be used to browse and search its documentation. The [LiveKit CLI](https://docs.livekit.io/intro/basics/cli/) (`lk docs`) works with any coding agent that can run shell commands. Install it for your platform:

**macOS:**

```console
brew install livekit-cli
```

**Linux:**

```console
curl -sSL https://get.livekit.io/cli | bash
```

**Windows:**

```console
winget install LiveKit.LiveKitCLI
```

The `lk docs` subcommand requires version 2.15.0 or higher. Check your version with `lk --version` and update if needed. Once installed, your coding agent can search and browse LiveKit documentation directly from the terminal:

```console
lk docs search "voice agents"
lk docs get-page /agents/start/voice-ai-quickstart
```

See the [Using coding agents](https://docs.livekit.io/intro/coding-agents/) guide for more details, including MCP server setup.

The project includes a complete [AGENTS.md](AGENTS.md) file for these assistants. You can modify this file to suit your needs. To learn more about this file, see [https://agents.md](https://agents.md).

## Dev Setup

Install dependencies to a virtual environment:

```console
cd agent-starter-python
uv sync
```

Set up the environment by copying `.env.example` to `.env.local` and filling in the required keys:

- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `GROQ_API_KEY`
- `DEEPGRAM_API_KEY`
- `CARTESIA_API_KEY`
- `GOOGLE_SHEETS_SPREADSHEET_ID`
- `GOOGLE_SHEETS_WORKSHEET_NAME`
- `GOOGLE_SERVICE_ACCOUNT_EMAIL`
- `GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY`

For Google Sheets, share the spreadsheet with the service account email so it has edit access.

## Dashboard

The dashboard reads the same Google Sheet that the agent writes to. The automatic flow is:

Agent conversation -> `log_customer_request` tool -> Google Sheets row -> dashboard API -> browser refresh.

The dashboard browser polls `/api/dashboard` every 20 seconds, so new rows from the voice agent appear without manual export.

Run it locally:

```console
uv run gerti-dashboard
```

Then open:

```console
http://127.0.0.1:8765
```

The dashboard includes analytics, conversations, FAQ insights, escalations, revenue intent, customer intent, and all customers.

## Run the agent

Before your first run, you must download certain models such as [Silero VAD](https://docs.livekit.io/agents/logic/turns/vad/) and the [LiveKit turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector/):

```console
uv run python src/agent.py download-files
```

Next, run this command to speak to your agent directly in your terminal:

```console
uv run python src/agent.py console
```

To run the agent for use with a frontend or telephony, use the `dev` command:

```console
uv run python src/agent.py dev
```

In production, use the `start` command:

```console
uv run python src/agent.py start
```

## Tests

This project includes focused unit tests for the shop greeting and grounded catalog responses.

```console
uv run pytest
```
