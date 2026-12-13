# AWS Deployment, Security & Operations Guide

> **Important**: CloudFormation templates and scripts in `infra/` do **not** automatically provision paid AWS resources. Review parameters and approve deployment explicitly before executing AWS CLI commands.

## 1. VPC & Network Isolation (`infra/cloudformation/network-vpc.yaml`)
- **Public Subnets**: Host the Application Load Balancer / EC2 web ingress (`80`/`443` only; no SSH port `22` opened).
- **Private Subnets**: Host Amazon RDS PostgreSQL and VPC-attached Lambda functions with `PubliclyAccessible: false`.
- **Security Groups**: `RdsSecurityGroup` accepts TCP `5432` **exclusively** from `AppSecurityGroup`.

## 2. Database (`infra/cloudformation/database-rds.yaml`)
- **Engine**: Amazon RDS PostgreSQL 16 (`gp3`, `StorageEncrypted: true`).
- **Credentials**: Generated and rotated via AWS Secrets Manager (`smartspend/<env>/db-credentials`), never hardcoded in code or repo files.
- **Backups & Recovery**: 7-day automated backups (`BackupRetentionPeriod: 7`), `DeletionProtection: true`, `DeletionPolicy: Snapshot`, and PostgreSQL log exports to CloudWatch. Enable `MultiAZ: true` for high availability in production.

## 3. Compute, Storage, IAM & Alerts (`infra/cloudformation/app-ec2-s3-sns.yaml`)
- **Private S3 Bucket**: `PublicAccessBlockConfiguration` blocks all public ACLs/policies, enforces `AES256` server-side encryption, enables versioning, aborts incomplete multipart uploads after 7 days, and transitions non-current versions to `STANDARD_IA` after 30 days.
- **IAM Least Privilege**: EC2 uses an IAM Instance Profile (`AppRole`) with IMDSv2 required (`HttpTokens: required`), scoped to:
  - `s3:GetObject`, `PutObject`, `DeleteObject` on the receipts bucket only
  - `sns:Publish` on `AlertsTopic` only
  - `logs:CreateLogStream`, `PutLogEvents` on `/smartspend/<env>/backend`
  - `cloudwatch:PutMetricData`
  - `secretsmanager:GetSecretValue` on `smartspend/<env>/*`
  - `AmazonSSMManagedInstanceCore` for keyless Systems Manager access.
- **HTTPS**: Terminate TLS at an AWS Application Load Balancer (ACM certificate) or Nginx + Certbot on the EC2 host.

## 4. Serverless Monthly Summary (`infra/cloudformation/serverless-summary.yaml`)
- **EventBridge Rule**: `cron(0 3 1 * ? *)` triggers `app.lambda_handlers.monthly_summary.handler` on the 1st of every month.
- **Optional API Gateway**: HTTP API v2 exposes `GET /summary` backed by the same Lambda handler.

## 5. Operations, Systems Manager & AWS Config
- **AWS Systems Manager (SSM)**: Connect to EC2 securely without SSH keys or open port 22:
  ```bash
  aws ssm start-session --target <AppInstanceId>
  ```
- **AWS Config Recommended Managed Rules**:
  - `s3-bucket-public-read-prohibited` & `s3-bucket-public-write-prohibited`
  - `rds-storage-encrypted` & `rds-instance-public-access-check`
  - `ec2-imdsv2-check`
  - `restricted-ssh`
- **Database Migrations in Production**: Run `alembic upgrade head` via SSM Session Manager or CI/CD pre-deploy step before restarting containers.

## 6. Optional Amazon QuickSight Integration
For executive BI reporting beyond in-app Recharts analytics:
1. Create a QuickSight VPC Connection targeting `PrivateSubnets` and `AppSecurityGroup`.
2. Connect QuickSight to the private RDS PostgreSQL endpoint using a read-only PostgreSQL user.
3. Build SPICE datasets over `transactions`, `categories`, and `budgets` filtered by `user_id` or aggregate views.

## 7. Deployment Steps (Manual Approval Required)
Package and upload Lambda zip if deploying serverless stack, then run:
```bash
./infra/scripts/deploy-aws.sh
```
(Or `.\infra\scripts\deploy-aws.ps1` on Windows PowerShell).

## 8. Cost Considerations
- Local Docker mode costs **$0**.
- Minimal AWS pilot (`t3.small` EC2 + `db.t4g.micro` Single-AZ RDS + minimal S3/SNS/CloudWatch) avoids NAT Gateways unless private outbound internet is required, keeping baseline costs low. Tear down CloudFormation stacks when not in use.
