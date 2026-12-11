#!/bin/sh
# Put the built static site on the production host (AWS, stack regent-prod, since 09.12.2026).
# The old Alibaba host (47.89.176.201) only forwards traffic now: do not copy files there.
# Refuses to go on if a forbidden phrase is in the built pages (see check_phrases.py).
#
# Port 22 on the AWS host is closed, so the files go through S3 and SSM:
#   1. pack the built pages, 2. upload to s3://<bucket>/deploy-tmp/ (a mailbox, not a backup),
#   3. SSM tells the host to fetch it, check its sha256, keep a copy of what was there, unpack
#   into /opt/regent-v2, 4. our own object is removed (only that one key, never a prefix).
# Needs: `aws sso login --profile regent-admin`. Run build.py first after editing master.html.
set -eu
cd "$(dirname "$0")"
python3 check_phrases.py

export AWS_PROFILE="${AWS_PROFILE:-regent-admin}" AWS_REGION=us-east-1
INSTANCE=$(aws cloudformation describe-stack-resources --stack-name regent-prod \
  --query 'StackResources[?LogicalResourceId==`Instance`].PhysicalResourceId' --output text)
BUCKET=regent-backups-923284424825
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
PACK="/tmp/regent-v2-$STAMP.tgz"
KEY="deploy-tmp/regent-v2-$STAMP.tgz"
CMDS="/tmp/regent-v2-$STAMP.json"

COPYFILE_DISABLE=1 tar --exclude='.git' --exclude='*.py' --exclude='__pycache__' --exclude='deploy.sh' \
  --exclude='master.html' --exclude='.DS_Store' -czf "$PACK" .
SHA=$(shasum -a 256 "$PACK" | cut -d' ' -f1)
aws s3 cp --only-show-errors "$PACK" "s3://$BUCKET/$KEY"

printf '{"commands":["set -eu","aws s3 cp --only-show-errors s3://%s/%s /var/tmp/regent-v2-%s.tgz","echo %s  /var/tmp/regent-v2-%s.tgz | sha256sum -c -","tar -czf /var/tmp/regent-v2-before-%s.tgz -C /opt regent-v2","tar -xzf /var/tmp/regent-v2-%s.tgz -C /opt/regent-v2 --no-same-owner 2>/dev/null","ls /opt/regent-v2 | wc -l"]}\n' \
  "$BUCKET" "$KEY" "$STAMP" "$SHA" "$STAMP" "$STAMP" "$STAMP" > "$CMDS"
CID=$(aws ssm send-command --instance-ids "$INSTANCE" --document-name AWS-RunShellScript \
  --comment "regent-v2 landing deploy $STAMP" --parameters "file://$CMDS" --query Command.CommandId --output text)
sleep 15
aws ssm get-command-invocation --command-id "$CID" --instance-id "$INSTANCE" \
  --query '[Status,StandardOutputContent,StandardErrorContent]' --output text

aws s3 rm "s3://$BUCKET/$KEY"
echo "deployed $STAMP (the previous pages are kept on the host in /var/tmp/regent-v2-before-$STAMP.tgz)"
