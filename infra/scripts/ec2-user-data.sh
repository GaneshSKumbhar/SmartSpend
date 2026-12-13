#!/bin/bash
set -euo pipefail

# EC2 User Data bootstrap script for Amazon Linux 2023
# Administered via AWS Systems Manager Session Manager (no SSH port 22 needed)

dnf update -y
dnf install -y docker git nginx

systemctl enable --now docker
usermod -aG docker ec2-user

# Install Docker Compose v2 plugin
mkdir -p /usr/local/lib/docker/cli-plugins
curl -SL "https://github.com/docker/compose/releases/download/v2.32.4/docker-compose-linux-x86_64" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

mkdir -p /opt/smartspend
echo "Bootstrap complete. Connect via AWS Systems Manager Session Manager to configure /opt/smartspend/.env and deploy."
