# AEP + AWS AI Enrichment Pipeline 🦊

**When does Gen AI justify 150x the cost of SQL?**

This POC demonstrates an event-driven AWS pipeline that enriches Adobe Experience Platform (AEP) customer data using AWS Bedrock (Claude/Granite models). More importantly, it documents **when AI enrichment makes economic sense** — and when traditional ETL wins.

> *Wer billig kauft, kauft zweimal.* (Buy cheap, buy twice.) — But sometimes SQL is just the right tool.

> **Related:** [LinkedIn article on this POC](https://www.linkedin.com/pulse/when-gen-ai-justifies-150x-cost-paul-laudeman--aaucc/)

---

## The Finding

AI enrichment costs 20-150x more than SQL transformations. The business case only works when:

1. **SQL literally cannot do it** — unstructured text analysis (sentiment, intent, churn signals)
2. **It triggers high-value actions** — retention campaigns, fraud investigations, personalised offers
3. **Action value > 10x AI cost** — the economics must compound

With structured data alone? SQL wins. Add customer notes, call transcripts, support tickets? AI delivers 1,500x-2,500x ROI.

*Der Teufel steckt im Detail.* (The devil is in the details.) — And the details are in unstructured text.

---

## Architecture

![Architecture Diagram](docs/architecture.svg)

```
S3 Landing (CSV)
       │
       ▼
┌──────────────────┐
│  Ingest Lambda   │  Parse CSV, batch records, emit to EventBridge
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  EventBridge     │  Route events via claim-check pattern
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  AI Lambda       │  Enrich via Bedrock (Claude/Granite)
│  (Bedrock)       │  Text analysis: sentiment, churn signals, intent
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Persist Lambda  │  Write enriched output, trigger actions
└──────────────────┘
```

**Key Patterns:**
- **Claim-check pattern** — S3 for payloads, EventBridge for lightweight references (256KB limit)
- **Model flexibility** — Switch between Claude (accuracy) and Granite (cost) via environment variable
- **Retry logic** — Exponential backoff for Bedrock 429s

---

## Project Structure

```
├── README.md
├── docs/
│   ├── DESIGN_DOCUMENT.md       # Full technical design + business case
│   └── AI_DECISION_FRAMEWORK.md # When to use AI vs SQL
├── src/
│   ├── lambda_ingest/           # CSV parsing, batching
│   ├── lambda_ai_transform/     # Bedrock enrichment
│   ├── lambda_persist/          # Final output + action triggers
│   └── terraform/               # Infrastructure as Code
├── sample_data/
│   └── customer_sample_1.csv    # Example input
└── build.sh                     # Package Lambdas for deployment
```

---

## Quick Start

### Prerequisites
- AWS CLI configured with appropriate credentials
- Terraform v1.5+
- Python 3.12

### Deploy

```bash
# 1. Package Lambda functions
./build.sh

# 2. Configure Terraform
cd src/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your bucket names

# 3. Deploy infrastructure
terraform init
terraform plan
terraform apply

# 4. Upload sample data to trigger pipeline
aws s3 cp sample_data/customer_sample_1.csv s3://YOUR-LANDING-BUCKET/
```

### Monitor

```bash
# Watch Lambda logs
aws logs tail /aws/lambda/aep_poc_lambda_ingest --follow
aws logs tail /aws/lambda/aep_poc_lambda_ai --follow
aws logs tail /aws/lambda/aep_poc_lambda_persist --follow
```

---

## Model Selection

Per-token pricing on AWS Bedrock (current as of May 2026 ~ verify in the Bedrock console for your region):

| Model | Input ($/1M tok) | Output ($/1M tok) | Accuracy | Best For |
|-------|------------------|-------------------|----------|----------|
| **Granite 3 8B** | $0.03 | $0.20 | 85-87% | Ultra-cost-optimised |
| **Granite 3 13B** | ~$0.10 | ~$0.40 | 88-90% | Best cost/accuracy balance |
| **Claude Haiku 4.5** | $1.00 | $5.00 | 92-94% | Accuracy-focused, low latency |
| **Claude Sonnet 4.6** | $3.00 | $15.00 | 95-96% | Highest accuracy at scale |
| **Claude Opus 4.7** | $5.00 | $25.00 | 96-97% | Reasoning-heavy enrichment |

> **Cost lever:** Bedrock supports prompt caching for Claude models, cutting input cost by up to 90% on repeated system prompts and few-shot examples ~ the dominant input pattern in this pipeline. Batch API gives a flat 50% discount when latency isn't critical.

> **Per-record monthly estimates** (Granite 8B: $1,700 · Granite 13B: $3,400 · Claude Haiku: $6,750 · Claude Sonnet: $81,000 at 1M records) come from the [original cost analysis in the LinkedIn article](https://www.linkedin.com/pulse/when-gen-ai-justifies-150x-cost-paul-laudeman--aaucc/) and assume a representative token budget per record. Re-derive against your own workload.

Switch models via environment variable:
```bash
# IBM Granite (cost-optimised path)
MODEL_BACKEND=granite
MODEL_ID=ibm.granite-3-8b-instruct-v1:0

# Claude on Bedrock (accuracy path)
MODEL_BACKEND=claude
MODEL_ID=anthropic.claude-haiku-4-5-20251001-v1:0
# or claude-sonnet-4-6, claude-opus-4-7 ~ check Bedrock for the regional inference profile ID
```

---

## The Decision Framework

**Use SQL/Data Distiller when:**
- All data is structured (demographics, usage, transactions)
- Transformations are deterministic (CASE, CONCAT, aggregations)

**Use AI when:**
- You have unstructured text (notes, emails, transcripts)
- You need sentiment/intent analysis
- Enrichments trigger actions worth >$100/customer

See [docs/AI_DECISION_FRAMEWORK.md](docs/AI_DECISION_FRAMEWORK.md) for the complete framework.

---

## Documentation

- **[Design Document](docs/DESIGN_DOCUMENT.md)** — Full architecture, cost analysis, implementation details
- **[AI Decision Framework](docs/AI_DECISION_FRAMEWORK.md)** — When AI is worth 150x the cost

---

## Tech Stack

- **Compute:** AWS Lambda (Python 3.12)
- **AI/ML:** AWS Bedrock (Claude, Granite)
- **Events:** Amazon EventBridge
- **Storage:** Amazon S3
- **IaC:** Terraform

---

## Author

Paul Laudeman — Principal AWS/Adobe Architect 🦊

*Übung macht den Meister.* (Practice makes the master.)

---

## License

MIT License — see [LICENSE](LICENSE)
