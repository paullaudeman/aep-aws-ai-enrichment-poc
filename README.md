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

| Model | Monthly Cost (1M records) | Accuracy | Best For |
|-------|--------------------------|----------|----------|
| **Granite 8B** | $1,700 | 85-87% | Ultra-cost-optimised |
| **Granite 13B** | $3,400 | 88-90% | Best cost/accuracy balance |
| **Claude Haiku** | $6,750 | 92-94% | Accuracy-focused |
| **Claude Sonnet** | $81,000 | 95-96% | Highest accuracy |

Switch models via environment variable:
```bash
MODEL_BACKEND=granite  # or "claude"
MODEL_ID=ibm.granite-3-8b-instruct-v1:0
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
