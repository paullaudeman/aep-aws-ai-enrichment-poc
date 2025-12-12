terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.20"
    }
  }
}

provider "aws" {
  region = var.region
}

###############################################
# EventBridge Bus for the AEP AI PoC
###############################################

resource "aws_cloudwatch_event_bus" "aep_poc_bus" {
  name = "aep-poc-bus"
  tags = {
    Project = var.project_tag
  }
}
