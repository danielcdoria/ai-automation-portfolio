# AI Automation Portfolio

[One sentence: who you are and what this repo shows.]

## Project 1: AI Lead Gatekeeper

**Problem:** Usually, most of businesses lose hot leads, because they are giving their attention to cold or warm leads instead replying first the hot ones. So than they take a long time to reply the hot leads.

**Solution:** The workflow receive the informations through HTTPS Post so that will analyze the message of the possible cliente and will split the lead by three types: hot, warm and cold. The owner of the businesses will only receive the hot one, while the warm and cold will be only put into the CRM.

### How it works
1. **Webhook** – receives the informations through HTTPS Post
2. **Claude (Anthropic)** – the ai will analyze the message and return if it is hot, warm or cold
3. **Edit Fields** – exist to convert the data to something manipulable
4. **If** – if the lead is hot the onwner will receive the alert, else will just put into the CRM

### Tech stack
n8n, Docker Compose, Claude API (Haiku), Webhooks, JSON

### How to run it
1. Start n8n:
   ```bash
   cd n8n && docker compose up -d
   ```
2. Open http://localhost:5678 and import `workflows/01 - Porteiro de leads.json`
3. Add your own Anthropic API key in **Credentials** (no keys are stored in this repo)
4. Click **Execute workflow** and send a test lead:
   ```bash
   curl -X POST http://localhost:5678/webhook-test/novo-lead \
     -H "Content-Type: application/json" \
     -d '{"nome":"Maria","email":"maria@example.com","empresa":"Pousada Sol","mensagem":"I need a website with online booking this month. Budget up to $600."}'
   ```

### Example output
```json
{"classificacao": "hot", "motivo": "[write here the reason Claude gave you]"}
```

### Next steps
- [2 or 3 things you plan to add, e.g. Slack alert, CRM, error handling]
