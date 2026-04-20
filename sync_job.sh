#!/bin/bash
# Sync Job Script
# This simple script uses rsync to push dynamic application state 
# from the AWS Primary node to the GCP Secondary node to maintain consistency.
# In a real environment, you might use managed DB replication.

AWS_IP=$1
GCP_IP=$2
SYNC_DIR="/srv/app_data/"
SSH_KEY_PATH="~/.ssh/id_rsa"

if [ -z "$AWS_IP" ] || [ -z "$GCP_IP" ]; then
    echo "Usage: ./sync_job.sh <AWS_PRIMARY_IP> <GCP_SECONDARY_IP>"
    exit 1
fi

echo "Starting data synchronization from $AWS_IP to $GCP_IP..."

# Assumes this script runs on the AWS node or a management box that has SSH access to both
rsync -avz -e "ssh -i $SSH_KEY_PATH -o StrictHostKeyChecking=no" \
    ec2-user@${AWS_IP}:${SYNC_DIR} \
    user@${GCP_IP}:${SYNC_DIR}

if [ $? -eq 0 ]; then
    echo "State synchronization complete at $(date)."
else
    echo "State synchronization failed."
fi
