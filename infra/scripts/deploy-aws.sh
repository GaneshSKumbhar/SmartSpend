#!/bin/bash
set -euo pipefail

# Explicit manual deployment helper for SmartSpend AWS CloudFormation stacks.
# Review all parameters and confirm AWS costs before executing.

AWS_REGION="${AWS_REGION:-ap-south-1}"
ENV_NAME="${ENV_NAME:-production}"

echo "Deploying SmartSpend VPC stack in ${AWS_REGION}..."
aws cloudformation deploy \
  --region "${AWS_REGION}" \
  --stack-name "smartspend-network" \
  --template-file infra/cloudformation/network-vpc.yaml \
  --parameter-overrides EnvironmentName="${ENV_NAME}"

echo "Deploying SmartSpend Private RDS PostgreSQL stack..."
aws cloudformation deploy \
  --region "${AWS_REGION}" \
  --stack-name "smartspend-db" \
  --template-file infra/cloudformation/database-rds.yaml \
  --parameter-overrides EnvironmentName="${ENV_NAME}" NetworkStackName="smartspend-network"

echo "Deploying SmartSpend App EC2, Private S3, IAM, SNS, and CloudWatch stack..."
aws cloudformation deploy \
  --region "${AWS_REGION}" \
  --stack-name "smartspend-app" \
  --template-file infra/cloudformation/app-ec2-s3-sns.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides EnvironmentName="${ENV_NAME}" NetworkStackName="smartspend-network"
