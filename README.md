# AI Automation Portfolio

I'm a software developer from Brazil building AI-powered automations with n8n and the Claude API. Each project includes the workflow file and instructions to run it locally.

## Project 1: AI Lead Gatekeeper

**Problem:** Small businesses lose hot leads because every message gets the same treatment. By the time someone replies, the lead has already hired a competitor.

**Solution:** Every new lead is classified by Claude as hot, warm or cold. All leads are saved to HubSpot with the classification, the AI's reasoning and the budget, and hot leads trigger an instant Slack alert.

### How it works

```mermaid
flowchart LR
    A[Webhook<br/>POST /new-lead] --> B[Claude<br/>classify lead]
    B --> C[Edit Fields<br/>parse JSON]
    C --> D{Switch}
    D -- hot --> E[Slack alert<br/>#hot-leads]
    D -- hot --> F[HubSpot<br/>upsert contact]
    D -- warm --> F
    D -- cold --> F
    D -- unexpected --> G[Fallback<br/>for review]
```

1. **Webhook** receives the lead (name, email, company, message) through an HTTP POST request.
2. **Claude (Haiku)** reads only the company and the message, and returns JSON with `classification`, `reason` and `budget`.
3. **Edit Fields** parses Claude's text response into typed fields. This is the workflow's data contract: every node after it reads from one consistent shape.
4. **Switch** routes by classification. Hot leads go to Slack and HubSpot; warm and cold go to HubSpot only.
5. **HubSpot** creates or updates the contact by email (upsert), so a lead who writes twice is never duplicated.

### Design decisions
- **Webhook authentication:** requests without the secret header are rejected before any AI call, so spam can't burn API credits.
- **Structured output:** the prompt asks for JSON only, and the budget is a number or `null`, never text. The next steps can filter and compare it reliably.
- **No reliance on response position:** Claude may return a "thinking" block before the answer, so the workflow finds the text block by type instead of by index.
- **Fallback route:** any unexpected classification goes to a separate branch instead of disappearing silently.
- **Explicit rules for edge cases:** a 30-day definition of "short deadline", the lower value for budget ranges, and a tie-break rule ("no rush" means warm at most) keep results consistent.
- **Prompt injection defense:** the prompt tells the model to treat the lead's message as data. Tested with a message asking to be classified as hot: it was classified as cold/spam.
- **Data minimization:** the email and name are never sent to the AI.
- **No guessing:** budgets in other currencies are set to `null` instead of asking the model to convert them, since it doesn't know today's exchange rate.
- **Least privilege:** the Slack bot only has `chat:write`, and the HubSpot service key only has contact read/write and schema read scopes.
- **Typed CRM fields:** `Lead Classification` is a dropdown that only accepts hot, warm or cold, so bad data is rejected instead of stored.
- - **Retries:** every node that calls an external service retries 3 times with a 2-second wait, so short outages don't lose leads.
- **Error alerts:** if a run still fails, a separate error workflow posts the workflow name, the failing node, the error message and a link to the execution in a Slack channel.
- **Customer reply doesn't depend on the CRM:** the confirmation email runs in parallel with HubSpot, so a CRM failure never blocks the reply.

### Tech stack
n8n (self-hosted with Docker Compose), Claude API, Slack API, HubSpot CRM API, webhooks, JSON

### How to run it

1. Start n8n:
   ```bash
   cd n8n && docker compose up -d
   ```
2. Open http://localhost:5678 and import `workflows/01-ai-lead-gatekeeper.json`.
3. Add your own credentials in n8n (no keys are stored in this repo):
   - **Anthropic:** API key from the Claude Console.
   - **Slack:** a Slack app with the `chat:write` bot scope, invited to a `#hot-leads` channel (Bot User OAuth Token + Signing Secret).
   - **HubSpot:** a service key with `crm.objects.contacts.read`, `crm.objects.contacts.write` and `crm.schemas.contacts.read`.
4. In HubSpot, create three contact properties: `Lead Classification` (dropdown: hot, warm, cold), `AI Reason` (multi-line text) and `Budget (USD)` (number).
5. The webhook requires header authentication. In n8n, create a **Header Auth** credential named `X-Webhook-Token` with a long random secret (e.g. `openssl rand -hex 32`) and select it in the Webhook node. Store the secret in a shell variable without saving it to your history:
   ```bash
   read -s "WEBHOOK_TOKEN?Token: " && export WEBHOOK_TOKEN
   ```
   Then click **Execute workflow** and send test leads:

   **Hot** (Slack + HubSpot)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Sarah","email":"sarah@test.com","company":"Seaside Inn","message":"I need a website with online booking by the end of the month. Budget is $1,500 to $2,000."}'
   ```
   **Warm** (HubSpot only)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Mike","email":"mike@test.com","company":"Pine Lodge","message":"We want to redo our website. Budget around $800, no rush."}'
   ```
   **Cold** (HubSpot only)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Tom","email":"tom@test.com","company":"-","message":"Do you fix laptops?"}'
   ```
   **Without the token** (rejected before any AI call)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -d '{"name":"Spam","email":"spam@test.com","company":"-","message":"spam"}'
   ```

### Example output
```json
{
  "name": "Sarah",
  "email": "sarah@test.com",
  "company": "Seaside Inn",
  "message": "I need a website with online booking by the end of the month. Budget is $1,500 to $2,000.",
  "classification": "hot",
  "reason": "Clear need with a deadline under 30 days and a stated budget.",
  "budget": 1500
}
```

### Next steps
- Instant email reply to every lead (Gmail)
- Verify webhook requests so only the real form can trigger the workflow
- Error workflow that alerts me when any step fails
- Replace the curl tests with a real web form
- 2-minute demo video
