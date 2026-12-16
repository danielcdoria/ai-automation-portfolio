# 03 - Document Intake with Human Approval

An n8n workflow that reads receipt images, extracts the fields with Claude vision, checks the numbers with code, stores everything in Postgres, and asks a human in Slack when something looks wrong. All documents in this project are fictional.

## What it does

1. A receipt image arrives by **Gmail attachment**, **webhook POST** or **web form**.
2. The code computes a SHA-256 hash of the file and checks Postgres. A file already processed stops here, before Claude is called, so a duplicate costs nothing.
3. **Claude Haiku 5.5** reads the image and returns JSON only: issuer, date, items, printed total.
4. **Code** validates the result: parses the JSON, sums the items, compares the sum with the printed total, flags missing fields, and computes the cost of the call.
5. The document is saved in Postgres.
6. If it needs review, a Slack message with **Approve / Disapprove** buttons is sent and the workflow waits. The decision updates the status in Postgres.

## Diagram

```mermaid
flowchart TD
    A["Gmail attachment / Webhook / Form"] --> B["Extract file as base64"]
    B --> C["SHA-256 hash"]
    C --> D{"Already in Postgres?"}
    D -- yes --> X["Stop silently"]
    D -- no --> E["Claude Haiku 5.5 reads the receipt"]
    E --> F["Code validates: parse, sum of items, missing fields, cost"]
    F --> G[("Save to Postgres")]
    G --> H{"Needs review?"}
    H -- no --> I["Status: approved"]
    H -- yes --> J["Slack: Approve / Disapprove"]
    J --> K["Record decision in Postgres"]
```

## Who decides what

| Decision | Who decides | Why |
| --- | --- | --- |
| Reading the text on the image | Claude | Vision is what the model is good at |
| Hash, duplicate check | Code | Deterministic, no tokens spent |
| Sum of items equals the total | Code | Claude reads what is printed and never calculates |
| Missing issuer, date, total or items | Code | A null from Claude is respected, never filled in |
| Approve or reject a doubtful document | Human | Money documents need a person |

## Data

Table `documents`: `file_hash` (unique), `file_name`, `issuer`, `doc_date`, `total`, `sum_items`, `items` (JSONB), `status` (`approved`, `needs_review`, `rejected`), `reasons` (JSONB), `cost_usd`, `created_at`.

Reasons for review: `sum_mismatch`, `missing_field`, `parse_error`.

## Evaluation

`eval/p3/` has 20 synthetic receipts (ok, sum mismatch, missing total, missing date, blurry), a `ground_truth.json` and `run_eval_p3.py`. The script sends each file to the webhook, waits for the row in Postgres and compares issuer, date, total, item amounts, status and reasons.

- Result: **20/20 fully correct**
- Average cost: **US$ 0.000197 per document**
- Results are saved in `eval/p3/results.json` and `results.md`

Limitation: the set is synthetic and clean. There are no tilted photos or handwriting, so the score says nothing about messy real-world scans.

## Error handling

- **Retry on fail** (3 tries, 2 s apart) on the Claude and Slack nodes.
- **Error workflow** `99 - Error alerts` posts the failing node and error message to `#automation-errors`.
- **Failure before saving** leaves no row, so the same file can be sent again. Tested.
- **Failure after saving** (for example Slack down) leaves the row as `needs_review` and nobody is asked. The hash then blocks a resend. This is the stuck document case. Tested.
- **Weekly summary** (`03c - Weekly summary`) emails every Monday at 8:00: 7-day totals, total cost and the list of documents stuck in `needs_review` for more than 1 hour. Files named `eval_*` are excluded.

Not covered: a stuck document is reported but not retried automatically. Someone deletes its row and sends the file again.

## Decisions worth knowing

- The duplicate check runs before Claude, so repeats never spend tokens.
- The Postgres node drops the binary file, so a Merge node restores it before the Claude call.
- Eval files (`eval_*`) skip Slack so the evaluation does not flood the channel.
- The database password lives only in the password manager and in `n8n/.env`, which is git-ignored.

## Files

- `workflows/03-document-intake.json` - the main workflow
- `workflows/03b-setup-database.json` - creates the table
- `workflows/03c-weekly-summary.json` - the weekly email
- `eval/p3/` - receipts, ground truth, runner and results
- `n8n/docker-compose.yml` - n8n, Ollama and Postgres 16

## Run the evaluation

From the repo root, with n8n and Postgres running and the workflow published:

```
read -s "WEBHOOK_TOKEN?Token: " && export WEBHOOK_TOKEN
python3 eval/p3/run_eval_p3.py
```

Delete old rows with the same content first, otherwise the hash check stops the file before it is evaluated.
