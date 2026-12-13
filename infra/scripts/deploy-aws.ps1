param(
    [string]$Region = "ap-south-1",
    [string]$EnvName = "production"
)

$ErrorActionPreference = "Stop"

Write-Host "Deploying SmartSpend VPC stack in $Region..."
aws cloudformation deploy `
  --region $Region `
  --stack-name "smartspend-network" `
  --template-file "infra/cloudformation/network-vpc.yaml" `
  --parameter-overrides "EnvironmentName=$EnvName"

Write-Host "Deploying SmartSpend Private RDS PostgreSQL stack..."
aws cloudformation deploy `
  --region $Region `
  --stack-name "smartspend-db" `
  --template-file "infra/cloudformation/database-rds.yaml" `
  --parameter-overrides "EnvironmentName=$EnvName" "NetworkStackName=smartspend-network"

Write-Host "Deploying SmartSpend EC2, S3, IAM, SNS, and CloudWatch stack..."
aws cloudformation deploy `
  --region $Region `
  --stack-name "smartspend-app" `
  --template-file "infra/cloudformation/app-ec2-s3-sns.yaml" `
  --capabilities CAPABILITY_NAMED_IAM `
  --parameter-overrides "EnvironmentName=$EnvName" "NetworkStackName=smartspend-network"
