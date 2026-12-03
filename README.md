# AI Automation Portfolio

I'm a Brazilian developer that build automations using ai

## Project 1: AI Lead Gatekeeper

**Problem:** Many businesses lose hot leads because they treat every message the same way. Cold and warm leads take their time, and the hot ones wait too long for a reply.

**Solution:** This workflow receives the lead data through an HTTP POST request, and Claude classifies each lead as hot, warm or cold. Hot leads trigger an alert to the owner, while warm and cold leads are only added to the CRM. *(The alert and CRM steps are currently placeholders.)*

### How it works
1. **Webhook** – receives the lead data (name, email, company, message) through an HTTP POST request.
2. **Claude (Anthropic)** – reads the company and the message and returns a JSON with the classification and the reason. The email is not sent to the AI (data minimization).
3. **Edit Fields** – parses Claude's text response into structured fields, so the next node can read them.
4. **If** – if the lead is hot, it goes to the alert branch; otherwise, it goes to the CRM branch.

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
