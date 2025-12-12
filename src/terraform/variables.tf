variable "region" {
  type    = string
  default = "us-east-1"
}

variable "event_bus_name" {
  type    = string
  default = "aep-poc-bus"
}

variable "input_bucket_name" {
  type        = string
  description = "Landing bucket name"
}

variable "processed_bucket_name" {
  type        = string
  description = "Processed bucket name"
}

variable "ref_bucket_name" {
  type        = string
  description = "S3 bucket used to store claim-check batches and enriched AI outputs"
}

variable "output_bucket_name" {
  type        = string
  description = "S3 bucket used by the persist lambda to write final persisted data"
}

variable "batch_size" {
  type        = number
  default     = 1000
  description = "Lambda ingest batch size"
}

variable "max_records_per_model_call" {
  type        = number
  default     = 100
  description = "Chunk size for AI lambda model calls"
}

variable "project_tag" {
  description = "Project tag for AWS resources"
  type        = string
}

variable "model_id" {
  type        = string
  description = "Full Bedrock model ID (Claude or Granite) used by the AI transform lambda"
}
