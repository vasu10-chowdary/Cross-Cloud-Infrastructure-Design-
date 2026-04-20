import time
import boto3
import os
import datetime
import numpy as np
from sklearn.linear_model import LinearRegression

# Environment setup
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
ROUTE53_HOSTED_ZONE_ID = os.getenv("ROUTE53_HOSTED_ZONE_ID")
RECORD_NAME = os.getenv("RECORD_NAME")
AWS_RECORD_SET_ID = os.getenv("AWS_RECORD_SET_ID", "primary-aws")
GCP_RECORD_SET_ID = os.getenv("GCP_RECORD_SET_ID", "secondary-gcp")

cloudwatch = boto3.client('cloudwatch', region_name=AWS_REGION)
route53 = boto3.client('route53', region_name=AWS_REGION)

def get_cpu_metrics():
    """Fetch CPU Utilization metrics from CloudWatch for the last hour"""
    end_time = datetime.datetime.utcnow()
    start_time = end_time - datetime.timedelta(minutes=60)
    
    # Example querying arbitrary app metrics, usually you filter by AutoScalingGroup or InstanceId
    response = cloudwatch.get_metric_statistics(
        Namespace='AWS/EC2',
        MetricName='CPUUtilization',
        StartTime=start_time,
        EndTime=end_time,
        Period=300, # 5 min intervals
        Statistics=['Average']
    )
    datapoints = response['Datapoints']
    # Sort by timestamp
    datapoints.sort(key=lambda x: x['Timestamp'])
    
    if not datapoints:
        return []
    return [dp['Average'] for dp in datapoints]

def predict_traffic(history):
    """Predict next interval traffic metric using simple Linear Regression"""
    if len(history) < 2:
        return 50.0 # Default assumption if no data
        
    X = np.array(range(len(history))).reshape(-1, 1)
    y = np.array(history)
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict the next point in time
    next_X = np.array([[len(history)]])
    prediction = model.predict(next_X)[0]
    return prediction

def update_route53_weights(aws_weight, gcp_weight):
    """Update Route 53 Weighted DNS records"""
    print(f"Updating Route53 Routing Weights -> AWS: {aws_weight}, GCP: {gcp_weight}")
    try:
        response = route53.change_resource_record_sets(
            HostedZoneId=ROUTE53_HOSTED_ZONE_ID,
            ChangeBatch={
                'Comment': 'AI-driven failover update',
                'Changes': [
                    {
                        'Action': 'UPSERT',
                        'ResourceRecordSet': {
                            'Name': RECORD_NAME,
                            'Type': 'A',
                            'SetIdentifier': AWS_RECORD_SET_ID,
                            'Weight': aws_weight,
                            # Fetch current AWS IP / ELB Alias here dynamically (omitted for brevity)
                            'ResourceRecords': [{'Value': '1.1.1.1'}] 
                        }
                    },
                    {
                        'Action': 'UPSERT',
                        'ResourceRecordSet': {
                            'Name': RECORD_NAME,
                            'Type': 'A',
                            'SetIdentifier': GCP_RECORD_SET_ID,
                            'Weight': gcp_weight,
                            # Fetch current GCP IP dynamically (omitted for brevity)
                            'ResourceRecords': [{'Value': '2.2.2.2'}] 
                        }
                    }
                ]
            }
        )
        print("Route53 Update response status:", response['ResponseMetadata']['HTTPStatusCode'])
    except Exception as e:
        print("Failed to update Route 53:", str(e))

def main():
    print("Starting AI Failover Predictor Service...")
    while True:
        try:
            metrics = get_cpu_metrics()
            print(f"Historical CPU metrics: {metrics}")
            
            predicted_cpu = predict_traffic(metrics)
            print(f"Predicted next CPU interval: {predicted_cpu}%")
            
            # Simple thresholding logic based on predicted stress
            if predicted_cpu > 80.0:
                print("WARNING: High traffic predicted. Shifting 100% traffic to GCP standby.")
                update_route53_weights(aws_weight=0, gcp_weight=255)
            elif predicted_cpu > 60.0:
                print("NOTICE: Moderate elevated load predicted. Load balancing 50-50 across AWS and GCP.")
                update_route53_weights(aws_weight=128, gcp_weight=128)
            else:
                print("INFO: Normal traffic predicted. Keeping traffic on AWS Primary.")
                update_route53_weights(aws_weight=255, gcp_weight=0)
                
        except Exception as e:
            print("Error in prediction loop:", str(e))
            
        time.sleep(300) # Sleep for 5 minutes

if __name__ == "__main__":
    main()
