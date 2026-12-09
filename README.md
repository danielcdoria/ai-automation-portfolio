# AI Automation Portfolio

I'm a software developer from Brazil building AI-powered automations with n8n and the Claude API. Each project includes the workflow files and instructions to run it locally.

## Project 1: AI Lead Gatekeeper

▶ **[Watch the 2-minute demo](https://www.youtube.com/watch?v=nEmDo_03kqc)**

**Problem:** Small businesses lose hot leads because every message gets the same treatment. By the time someone replies, the lead has already hired a competitor.

**Solution:** Every new lead gets an instant confirmation email and is classified by Claude as hot, warm or cold. All leads are saved to HubSpot with the classification, the AI's reasoning and the budget, and hot leads trigger an instant Slack alert. If anything fails, a separate error workflow alerts the team.

### How it works

```mermaid
flowchart LR
  F[n8n Form Trigger] --> N[Normalize Input]
  W[Webhook + Header Auth] --> N
  N --> C[Claude Haiku: classify]
  C --> E[Edit Fields: typed contract]
  E --> S{Switch}
  S -->|hot| SL[Slack #hot-leads]
  S -->|hot / warm / cold| H[Upsert contact in HubSpot]
  S -->|hot / warm / cold| G[Gmail confirmation]
  H --> B{Budget informed?}
  B -->|yes| U[Update budget in HubSpot]
  S -->|fallback| X[Unexpected]
```

1. **Entry points:** a public **form** (n8n Form Trigger) or an authenticated **webhook** receives the lead (name, email, company, message and an optional budget). Webhook requests without the secret header are rejected.
2. **Normalize Input** turns both sources into one shape. The webhook delivers fields inside `body`, while the form delivers them by label, so this node makes everything after it independent of where the lead came from. It also cleans the budget (see *Empty is not zero* below).
3. **Claude (Haiku)** reads the company, the message and the budget typed in the form (if any), and returns JSON with `classification`, `reason` and `budget`.
4. **Edit Fields** parses Claude's text response into typed fields. This is the workflow's data contract: every node after it reads from one consistent shape. A budget typed in the form wins over the one Claude extracted from the message.
5. **Switch** routes by classification. Hot leads also trigger a Slack alert; every valid lead gets a confirmation email and is saved to HubSpot.
6. **Gmail** sends a confirmation with a response time based on the classification ("within the next hour" for hot leads, "within 2 business days" for the others). The classification itself is never shown to the lead.
7. **HubSpot** creates or updates the contact by email (upsert), so a lead who writes twice is never duplicated. The budget is only updated when the lead states one.
8. **Error workflow:** if any step fails after retries, a separate workflow posts an alert to `#automation-errors`.

## Entry points
- **Public form** (n8n Form Trigger): for prospects. Name, email and message are required; company and budget are optional.
- **API webhook** (Header Auth with `X-Webhook-Token`): for other systems.

Both go into a single **Normalize Input** node, so the rest of the flow reads one shape no matter where the lead came from.

> In production, the public form would sit behind a Cloudflare Worker (rate limiting, bot protection), and the webhook token would never be exposed to the browser.

### Design decisions
- **Webhook authentication:** requests without the secret header are rejected before any AI call, so spam can't burn API credits.
- **Structured output:** the prompt asks for JSON only, and the budget is a number or `null`, never text. The next steps can filter and compare it reliably.
- **No reliance on response position:** Claude may return a "thinking" block before the answer, so the workflow finds the text block by type instead of by index.
- **Fallback route:** any unexpected classification goes to a separate branch instead of disappearing silently.
- **Explicit rules for edge cases:** a 30-day definition of "short deadline", the lower value for budget ranges, and a tie-break rule ("no rush" means warm at most) keep results consistent.
- **Prompt injection defense:** the prompt tells the model to treat the lead's message as data. Tested with a message asking to be classified as hot: it was classified as cold/spam.
- **Data minimization:** the email and name are never sent to the AI.
- **No guessing:** budgets in other currencies are set to `null` instead of asking the model to convert them, since it doesn't know today's exchange rate.
- **No silent data loss:** found while testing: if a lead wrote twice and didn't mention the budget the second time, the CRM erased it. Now the budget is only updated when a new value comes in.
- **Empty is not zero:** n8n's Number type turns an empty value into `0`, and the form sends `0` for a blank number field. Zero would overwrite a real budget in HubSpot. The budget field is free text, cleaned of `$`, commas and spaces; empty or non-numeric input (e.g. "5k") becomes `null`, and `null` skips the budget update.
- **Typed budget beats AI-extracted budget:** if the prospect typed a budget, it wins; otherwise the flow falls back to what Claude extracted from the message.
- **One shape for every entry point:** the form and the webhook deliver data in different shapes, so a Normalize Input node sits in front of everything else. Adding a third entry point means mapping its fields once.
- **Customer reply doesn't depend on the CRM:** the confirmation email runs in parallel with HubSpot, so a CRM failure never blocks the reply.
- **Retries:** every node that calls an external service retries 3 times with a 2-second wait, so short outages don't lose leads.
- **Error alerts:** if a run still fails, a separate error workflow posts the workflow name, the failing node, the error message and a link to the execution.
- **Least privilege:** the Slack bot only has `chat:write`, and the HubSpot service key only has contact read/write and schema read scopes.
- **Typed CRM fields:** `Lead Classification` is a dropdown that only accepts hot, warm or cold, so bad data is rejected instead of stored.
- **Robust JSON parsing:** the workflow extracts the text between the first { and the last } before parsing, so markdown fences or extra text from the model don't break it.

### Tech stack
n8n (self-hosted with Docker Compose), Claude API, Slack API, HubSpot CRM API, Gmail API (OAuth2), webhooks, forms, JSON

### How to run it

1. Start n8n:
   ```bash
   cd n8n && docker compose up -d
   ```
2. Open http://localhost:5678 and import both files from `workflows/`.
3. Add your own credentials in n8n (no keys are stored in this repo):
   - **Anthropic:** API key from the Claude Console.
   - **Slack:** a Slack app with the `chat:write` bot scope, invited to `#hot-leads` and `#automation-errors` (Bot User OAuth Token + Signing Secret).
   - **HubSpot:** a service key with `crm.objects.contacts.read`, `crm.objects.contacts.write` and `crm.schemas.contacts.read`.
   - **Gmail:** a Google Cloud project with the Gmail API enabled and an OAuth client (Web application) using n8n's redirect URL. In testing mode, add your account as a test user.
4. In HubSpot, create three contact properties: `Lead Classification` (dropdown: hot, warm, cold), `AI Reason` (multi-line text) and `Budget (USD)` (number).
5. Publish the error workflow and select it as the **Error Workflow** in the main workflow's settings. Error alerts only fire for production runs.
6. The webhook requires header authentication. In n8n, create a **Header Auth** credential named `X-Webhook-Token` with a long random secret (e.g. `openssl rand -hex 32`) and select it in the Webhook node. Store the secret in a shell variable without saving it to your history:
   ```bash
   read -s "WEBHOOK_TOKEN?Token: " && export WEBHOOK_TOKEN
   ```
7. **Try the form:** open the *On form submission* node, copy the **Test URL** (or the **Production URL** once the workflow is published), fill it in and submit. **Use your own email address** (e.g. `you+sarah@gmail.com`), since the workflow sends real emails. Leave the budget blank to check that an existing budget is not overwritten.
8. **Try the webhook:** click **Execute workflow** and send test leads with curl:

   **Hot** (email + Slack + HubSpot)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Sarah","email":"you+sarah@gmail.com","company":"Seaside Inn","message":"I need a website with online booking by the end of the month. Budget is $1,500 to $2,000."}'
   ```
   **Warm** (email + HubSpot)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Mike","email":"you+mike@gmail.com","company":"Pine Lodge","message":"We want to redo our website. Budget around $800, no rush."}'
   ```
   **Cold** (email + HubSpot)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -H "X-Webhook-Token: $WEBHOOK_TOKEN" -d '{"name":"Tom","email":"you+tom@gmail.com","company":"-","message":"Do you fix laptops?"}'
   ```
   **Without the token** (rejected before any AI call)
   ```bash
   curl -X POST http://localhost:5678/webhook-test/new-lead -H "Content-Type: application/json" -d '{"name":"Spam","email":"spam@test.com","company":"-","message":"spam"}'
   ```
   After publishing the workflow, use `/webhook/new-lead` instead of `/webhook-test/new-lead`.

### Example output
```json
{
  "name": "Ana Souza",
  "email": "ana@example.com",
  "company": "Pousada Sol",
  "message": "We need to automate booking confirmations for our 3 inns, starting this month",
  "classification": "hot",
  "reason": "Clear need, timeline and budget",
  "budget": 5000
}
```

### Next steps
- Put the public form behind a small Cloudflare Worker, so the webhook secret never reaches the browser and the form gets rate limiting
- Export the workflows with a script instead of by hand
