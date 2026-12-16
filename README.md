# AI Automation Portfolio

I'm a software developer from Brazil building AI-powered automations with n8n and the Claude API. Every project includes the workflow files, how to run it locally, and how it was tested.

## Projects

| Project | What it does | Stack | Demo | Status |
|---|---|---|---|---|
| [AI Lead Gatekeeper](docs/01-ai-lead-gatekeeper.md) | Classifies every new lead as hot, warm or cold, alerts Slack on hot leads, saves all leads to HubSpot and emails a confirmation. | n8n, Claude, HubSpot, Slack, Gmail | [2-min video](https://www.youtube.com/watch?v=nEmDo_03kqc) | Done |
| [Guest Support RAG](docs/02-guest-support-rag.md) | Answers guest questions only from an inn's FAQ, cites the source, and hands off to a human on Slack when the answer isn't there. 30/30 on its evaluation set. | n8n, Claude, Ollama embeddings, vector store, Slack | [2-min video](https://youtu.be/JNQ2XkOzkts) | Done |
| [Document Intake with Human Approval](docs/03-document-intake.md) | Reads receipt images from Gmail, a webhook or a form, extracts the fields with Claude vision, checks the sums with code, stores everything in Postgres and asks a human on Slack when a document looks wrong. Skips duplicates by file hash. 20/20 on its evaluation set, about US$ 0.0002 per document. | n8n, Claude vision, Postgres, Slack, Gmail | [2-min video](https://youtu.be/T5bqeYQfKlA) | Done |

## What these projects have in common

- **Typed data contracts.** Claude returns JSON, and the workflow parses it into fixed fields before anything else uses it.
- **Defense against bad output.** Read the text block by type, cut to the JSON, and fall back safely if parsing fails.
- **Prompt-injection defenses.** User text is treated as data, never as instructions, and tested with injection attempts.
- **Reliability.** Protected webhooks (Header Auth), retries on external calls and a shared error workflow that alerts Slack.

## Repository structure

```
docs/        one page per project: architecture, design decisions, tests
workflows/   n8n workflow exports (import them into n8n)
eval/        evaluation scripts and results
n8n/         docker-compose.yml (n8n + Ollama + Postgres)
```

## Run locally

```bash
cd n8n
docker compose up -d
```

Then open http://localhost:5678 and import the workflows from `workflows/`. Each project page lists the credentials and steps it needs.

## Contact

[LinkedIn](https://www.linkedin.com/in/daniel-doria-520917297/)
