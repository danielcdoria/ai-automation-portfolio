# AI Automation Portfolio

I'm a software developer from Brazil building AI-powered automations with n8n and the Claude API. Each project in this repo includes the workflow file and instructions to run it locally.

## Project 1: AI Lead Gatekeeper

**Problem:** Many businesses lose hot leads because they treat every message the same way. Cold and warm leads take their time, and the hot ones wait too long for a reply.

**Solution:** This workflow receives the lead data through an HTTP POST request, and Claude classifies each lead as hot, warm or cold. Hot leads trigger an alert to the owner, while warm and cold leads are only added to the CRM. *(The alert and CRM steps are currently placeholders.)*

### How it works
1. **Webhook** – receives the lead data (name, email, company, message) through an HTTP POST request.
2. **Claude (Anthropic)** – reads the company and the message and returns a JSON with the classification and the reason. The email is not sent to the AI (data minimization).
3. **Edit Fields** – parses Claude's text response into structured fields, so the next node can read them.
4. **Switch** – routes each lead by classification: hot, warm or cold (each branch is currently a placeholder).

> **Language note:** the prompt and labels are in Portuguese because the target clients are Brazilian: `quente` = hot, `morno` = warm, `frio` = cold.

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
     -d '{"nome":"Mariana Souza","email":"mariana@example.com","empresa":"Pousada Mar Azul","mensagem":"Só queria saber quanto custa, seria mais pra frente mesmo."}'
   ```

### Example output (real run)
```json
{
  "nome": "Mariana Souza",
  "email": "mariana@example.com",
  "classificacao": "morno",
  "motivo": "Demonstra interesse em site para pousada, mas não informou prazo nem orçamento e indicou que seria mais para frente."
}
```

### Next steps
- Send a Slack alert for hot leads
- Add every lead to HubSpot CRM
- Add an error workflow for when the model returns invalid JSON
- Replace the curl test with a real web form
