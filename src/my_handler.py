
import json

def lambda_handler(event, context):
    """
    A simple Lambda function that returns a greeting.
    """
    print("Lambda function invoked.")
    print(f"Event: {event}")
    
    return {
        'statusCode': 200,
        'body': json.dumps('Hello from your new Spin CLI Lambda!')
    }
