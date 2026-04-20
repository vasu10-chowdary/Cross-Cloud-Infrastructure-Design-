variable "aws_region" {
  default = "us-east-1"
}

variable "gcp_project" {
  description = "The ID of the GCP project to deploy secondary infrastructure"
  type        = string
}

variable "gcp_region" {
  default = "us-central1"
}

variable "domain_name" {
  description = "The domain name for Route 53 e.g., example.com"
  type        = string
}
