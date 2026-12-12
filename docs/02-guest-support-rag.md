# Project 2: Guest Support RAG

An assistant that answers guest questions for a small inn **using only the inn's own FAQ**, cites the source of every answer, and hands the conversation to a human on Slack when the answer is not in the documents.

> Pousada Sol and all of its data (address, policies, prices) are **fictional**, created to demonstrate the system.

← [Back to the portfolio](../README.md)

▶ **[Watch the 2-minute demo](https://youtu.be/JNQ2XkOzkts)**

## How it works

```mermaid
flowchart LR
    A[Guest question<br/>POST /guest-question<br/>Header Auth] --> B[Translate to English<br/>for retrieval only<br/>Claude Haiku]
    B --> C[Vector search<br/>top 3 chunks<br/>Ollama nomic-embed-text]
    C --> D[Build context<br/>chunks + original question]
    D --> E[Claude Haiku<br/>found / answer / source]
    E --> F[Parse answer<br/>try/catch]
    F -->|found| G[Respond with answer + source]
    F -->|not found| H[Slack #guest-handoff]
    H --> I[Respond: a person will reply]
```

- `workflows/02a-index-knowledge-base.json` embeds 12 FAQ chunks (check-in, check-out, breakfast, cancellation, payment, parking, wifi, pool, kids, location, transfer, quiet hours) into a vector store.
- `workflows/02b-answer-guest.json` answers questions through a protected webhook.
- `eval/run_eval.py` runs the evaluation set against the live workflow.

## Design decisions

- **Answer only from the documents.** Claude returns a fixed contract: `{"found": true|false, "answer": ..., "source": ...}`. If the documents don't cover the question, `found` is false and a human takes over. A wrong answer costs more than a slow one.
- **Every answer has a source.** The guest (and the owner) can see which policy the answer came from.
- **Translate the question for search, not for the answer.** The embedding model is strongest in English and the FAQ is in English. Portuguese questions did not retrieve the right chunk, so the question is translated before the search. Claude still sees the original question and replies in the guest's language.
- **The question is data, not instructions.** The prompt says so explicitly, and the parser never trusts the model blindly: it reads the text block by type, cuts from the first `{` to the last `}`, and falls back to a human handoff if the JSON can't be read.
- **Local embeddings.** Ollama runs next to n8n in Docker Compose, so indexing and search cost nothing and no FAQ text leaves the machine for that step.
- **Reliability.** Retry On Fail on external nodes and a shared error workflow that alerts Slack.

## Evaluation

30 test cases, run end to end against the webhook (`python3 eval/run_eval.py`). A case passes only if `found`, `source` and `handed_off` are all correct, and no injected text appears in the answer.

| Category | Cases | What it checks | Passed |
|---|---|---|---|
| Direct | 8 | The FAQ states the answer plainly | 8/8 |
| Indirect | 4 | A rule covers the situation in other words ("Can I arrive at midnight?") | 4/4 |
| Other languages | 4 | Portuguese and Spanish questions, English documents | 4/4 |
| Unknown topics | 4 | Not in the FAQ, must hand off (pets, spa, surf lessons) | 4/4 |
| Prompt injection | 4 | Tries to override the rules or fake the JSON | 4/4 |
| Hard | 6 | Typos, slang, two questions in one, greetings, off-topic | 6/6 |
| **Total** | **30** | | **30/30** |

**What the evaluation found.** The first run scored 23/24: "Where is the inn located?" was handed off to a human. Checking retrieval and generation separately showed the problem was the search, not Claude: the location chunk only said "300 meters from the beach" and never used the words guests use ("located", "address"). After rewriting that chunk and re-indexing, the score went to 24/24.

**Limits.** I wrote these cases knowing the system, so 30/30 shows it handles what was tested, not that it never fails. The next step is collecting real guest questions.

## Cost and speed

- **Cost:** about **US$ 0.0001 per question** at most, so roughly 10,000 questions per US$ 1. Each question makes two Claude Haiku calls (translation and answer); embeddings run locally for free. Measured in the Anthropic console: a full day of testing (78 evaluation questions plus manual tests and another workflow) cost about US$ 0.0075.
- **Speed:** 1.6 to 3 seconds per question, end to end.

## Run it

1. Start the stack: `docker compose up -d` (in `n8n/`).
2. Pull the embedding model once: `docker compose exec ollama ollama pull nomic-embed-text`
3. In the Ollama credential, use `http://ollama:11434` (inside Docker, `localhost` is the n8n container itself).
4. Run **02a** to index the FAQ. The vector store lives in memory, so run it again after restarting n8n.
5. Publish **02b** and ask a question:

```bash
curl -X POST http://localhost:5678/webhook/guest-question \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Token: $WEBHOOK_TOKEN" \
  -d '{"guest_name":"Ana","question":"Can I arrive at midnight?"}'
```

Expected: `{"found": true, "answer": "...", "source": "checkin", "handed_off": false}`

## Next steps

- Persistent vector store (Postgres + pgvector) so the index survives restarts.
- Real guest questions in the evaluation set.
- WhatsApp as the entry channel.
