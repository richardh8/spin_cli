
import boto3
import os
import zipfile
import json
import time
from botocore.exceptions import ClientError

# --- Lambda Tools ---

def build_lambda(function_name: str, source_file: str, role_arn: str, handler: str = "lambda_function.lambda_handler", runtime: str = "python3.9"):
    """
    Builds and deploys an AWS Lambda function from a local source file.
    """
    zip_file_name = f"{function_name}.zip"
    try:
        with zipfile.ZipFile(zip_file_name, 'w') as zf:
            archive_name = os.path.basename(source_file)
            zf.write(source_file, arcname=archive_name)

        with open(zip_file_name, 'rb') as f:
            zipped_code = f.read()

        lambda_client = boto3.client('lambda')
        print(f"Creating Lambda function '{function_name}'...")
        response = lambda_client.create_function(
            FunctionName=function_name,
            Runtime=runtime,
            Role=role_arn,
            Handler=handler,
            Code={'ZipFile': zipped_code},
            Publish=True,
        )
        print(f"Successfully created function: {response['FunctionName']}")
        return response
    except ClientError as error:
        print(f"Error creating function: {error}")
        return str(error)
    finally:
        if os.path.exists(zip_file_name):
            os.remove(zip_file_name)

def describe_lambda(function_name: str):
    """Describes a Lambda function."""
    lambda_client = boto3.client('lambda')
    try:
        print(f"Describing Lambda function '{function_name}'...")
        response = lambda_client.get_function(FunctionName=function_name)
        return response['Configuration']
    except ClientError as error:
        print(f"Error describing function: {error}")
        return str(error)

def update_lambda_code(function_name: str, source_file: str):
    """Updates the code for an existing Lambda function."""
    zip_file_name = f"{function_name}.zip"
    try:
        with zipfile.ZipFile(zip_file_name, 'w') as zf:
            archive_name = os.path.basename(source_file)
            zf.write(source_file, arcname=archive_name)

        with open(zip_file_name, 'rb') as f:
            zipped_code = f.read()

        lambda_client = boto3.client('lambda')
        print(f"Updating code for Lambda function '{function_name}'...")
        response = lambda_client.update_function_code(
            FunctionName=function_name,
            ZipFile=zipped_code,
            Publish=True
        )
        print(f"Successfully updated function code.")
        return response
    except ClientError as error:
        print(f"Error updating function code: {error}")
        return str(error)
    finally:
        if os.path.exists(zip_file_name):
            os.remove(zip_file_name)

def delete_lambda(function_name: str):
    """Deletes a Lambda function."""
    lambda_client = boto3.client('lambda')
    try:
        print(f"Deleting Lambda function '{function_name}'...")
        response = lambda_client.delete_function(FunctionName=function_name)
        print(f"Successfully initiated deletion of function.")
        return response
    except ClientError as error:
        print(f"Error deleting function: {error}")
        return str(error)

# --- SQS Tools ---

def create_sqs_queue(queue_name: str):
    """Creates a new SQS queue."""
    sqs_client = boto3.client('sqs')
    try:
        print(f"Creating SQS queue '{queue_name}'...")
        response = sqs_client.create_queue(QueueName=queue_name)
        print(f"Successfully created queue. URL: {response['QueueUrl']}")
        return response
    except ClientError as error:
        print(f"Error creating queue: {error}")
        return str(error)

def get_sqs_queue_url(queue_name: str):
    """Gets the URL of an SQS queue."""
    sqs_client = boto3.client('sqs')
    try:
        response = sqs_client.get_queue_url(QueueName=queue_name)
        return response['QueueUrl']
    except ClientError as error:
        print(f"Error getting queue URL: {error}")
        return str(error)

def get_sqs_queue_arn(queue_url: str):
    """Gets the ARN of an SQS queue from its URL."""
    sqs_client = boto3.client('sqs')
    try:
        response = sqs_client.get_queue_attributes(QueueUrl=queue_url, AttributeNames=['QueueArn'])
        return response['Attributes']['QueueArn']
    except ClientError as error:
        print(f"Error getting queue ARN: {error}")
        return str(error)

def delete_sqs_queue(queue_url: str):
    """Deletes an SQS queue."""
    sqs_client = boto3.client('sqs')
    try:
        print(f"Deleting SQS queue at '{queue_url}'...")
        response = sqs_client.delete_queue(QueueUrl=queue_url)
        print(f"Successfully initiated deletion of queue.")
        return response
    except ClientError as error:
        print(f"Error deleting queue: {error}")
        return str(error)

# --- Lambda Event Source Mapping Tools ---

def create_lambda_event_source_mapping(function_name: str, event_source_arn: str):
    """Creates an event source mapping to trigger a Lambda from a source like SQS."""
    lambda_client = boto3.client('lambda')
    try:
        print(f"Creating event source mapping for '{function_name}'...")
        response = lambda_client.create_event_source_mapping(
            EventSourceArn=event_source_arn,
            FunctionName=function_name,
            Enabled=True
        )
        print(f"Successfully created event source mapping with UUID: {response['UUID']}")
        return response
    except ClientError as error:
        print(f"Error creating event source mapping: {error}")
        return str(error)

def delete_lambda_event_source_mapping(uuid: str):
    """Deletes a Lambda event source mapping."""
    lambda_client = boto3.client('lambda')
    try:
        print(f"Deleting event source mapping with UUID '{uuid}'...")
        response = lambda_client.delete_event_source_mapping(UUID=uuid)
        print(f"Successfully initiated deletion of event source mapping.")
        return response
    except ClientError as error:
        print(f"Error deleting event source mapping: {error}")
        return str(error)

# --- EKS Tools ---

def create_eks_cluster_role(role_name: str):
    """
    Creates the necessary IAM Role for the EKS Cluster control plane.
    """
    iam_client = boto3.client('iam')
    assume_role_policy_document = json.dumps({
        "Version": "2012-10-17",
        "Statement": [{"Effect": "Allow", "Principal": {"Service": "eks.amazonaws.com"}, "Action": "sts:AssumeRole"}]
    })

    try:
        print(f"Creating IAM role: {role_name}...")
        create_role_response = iam_client.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=assume_role_policy_document,
            Description="Allows EKS to manage clusters on your behalf."
        )
        time.sleep(10)
        print(f"Attaching policy 'AmazonEKSClusterPolicy' to role '{role_name}'...")
        iam_client.attach_role_policy(RoleName=role_name, PolicyArn="arn:aws:iam::aws:policy/AmazonEKSClusterPolicy")
        role_arn = create_role_response['Role']['Arn']
        print(f"Successfully created role '{role_name}' with ARN: {role_arn}")
        return {"role_name": role_name, "role_arn": role_arn}
    except ClientError as error:
        if error.response['Error']['Code'] == 'EntityAlreadyExists':
            print(f"Role '{role_name}' already exists. Fetching ARN.")
            role_arn = iam_client.get_role(RoleName=role_name)['Role']['Arn']
            return {"role_name": role_name, "role_arn": role_arn, "status": "already_exists"}
        else:
            print(f"Error creating cluster role: {error}")
            return str(error)

def create_eks_node_role(role_name: str):
    """
    Creates the necessary IAM Role for the EKS Worker Nodes.
    """
    iam_client = boto3.client('iam')
    assume_role_policy_document = json.dumps({
        "Version": "2012-10-17",
        "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]
    })

    try:
        print(f"Creating IAM role: {role_name}...")
        create_role_response = iam_client.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=assume_role_policy_document,
            Description="Allows EC2 instances to be used as EKS worker nodes."
        )
        time.sleep(10)
        print(f"Attaching policies to role '{role_name}'...")
        iam_client.attach_role_policy(RoleName=role_name, PolicyArn="arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy")
        iam_client.attach_role_policy(RoleName=role_name, PolicyArn="arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly")
        iam_client.attach_role_policy(RoleName=role_name, PolicyArn="arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy")
        role_arn = create_role_response['Role']['Arn']
        print(f"Successfully created role '{role_name}' with ARN: {role_arn}")
        return {"role_name": role_name, "role_arn": role_arn}
    except ClientError as error:
        if error.response['Error']['Code'] == 'EntityAlreadyExists':
            print(f"Role '{role_name}' already exists. Fetching ARN.")
            role_arn = iam_client.get_role(RoleName=role_name)['Role']['Arn']
            return {"role_name": role_name, "role_arn": role_arn, "status": "already_exists"}
        else:
            print(f"Error creating node role: {error}")
            return str(error)

def create_eks_cluster(cluster_name: str, role_arn: str, subnet_ids: list[str]):
    """
    Creates a new EKS cluster in the specified subnets.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Creating EKS cluster '{cluster_name}'...")
        response = eks_client.create_cluster(
            name=cluster_name,
            roleArn=role_arn,
            resourcesVpcConfig={
                'subnetIds': subnet_ids,
                'endpointPublicAccess': True,
                'endpointPrivateAccess': False
            }
        )
        cluster_info = response['cluster']
        print(f"Cluster creation initiated. It may take several minutes.")
        print(f"Name: {cluster_info['name']}")
        print(f"ARN: {cluster_info['arn']}")
        return cluster_info
    except ClientError as error:
        if error.response['Error']['Code'] == 'ResourceInUseException':
            print(f"Cluster '{cluster_name}' already exists.")
            cluster_info = eks_client.describe_cluster(name=cluster_name)['cluster']
            return {**cluster_info, "status": "already_exists"}
        else:
            print(f"Error creating EKS cluster: {error}")
            return str(error)

def create_eks_nodegroup(cluster_name: str, nodegroup_name: str, node_role_arn: str, subnet_ids: list[str]):
    """
    Creates a new managed node group for an EKS cluster.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Creating EKS node group '{nodegroup_name}' for cluster '{cluster_name}'...")
        response = eks_client.create_nodegroup(
            clusterName=cluster_name,
            nodegroupName=nodegroup_name,
            nodeRole=node_role_arn,
            subnets=subnet_ids,
            instanceTypes=['t3.medium'],
            scalingConfig={'minSize': 1, 'maxSize': 2, 'desiredSize': 1}
        )
        nodegroup_info = response['nodegroup']
        print(f"Node group creation initiated. It may take several minutes.")
        print(f"Name: {nodegroup_info['nodegroupName']}")
        print(f"ARN: {nodegroup_info['nodegroupArn']}")
        return nodegroup_info
    except ClientError as error:
        if error.response['Error']['Code'] == 'ResourceInUseException':
            print(f"Node group '{nodegroup_name}' already exists.")
            nodegroup_info = eks_client.describe_nodegroup(clusterName=cluster_name, nodegroupName=nodegroup_name)['nodegroup']
            return {**nodegroup_info, "status": "already_exists"}
        else:
            print(f"Error creating EKS node group: {error}")
            return str(error)

def update_nodegroup_scaling(cluster_name: str, nodegroup_name: str, min_size: int, max_size: int, desired_size: int):
    """
    Updates the scaling configuration for an EKS node group.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Updating scaling for node group '{nodegroup_name}'...")
        response = eks_client.update_nodegroup_config(
            clusterName=cluster_name,
            nodegroupName=nodegroup_name,
            scalingConfig={'minSize': min_size, 'maxSize': max_size, 'desiredSize': desired_size}
        )
        update_info = response['update']
        print(f"Update initiated with ID: {update_info['id']}")
        return update_info
    except ClientError as error:
        print(f"Error updating node group scaling: {error}")
        return str(error)

def delete_eks_nodegroup(cluster_name: str, nodegroup_name: str):
    """
    Deletes a managed node group from an EKS cluster.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Deleting node group '{nodegroup_name}' from cluster '{cluster_name}'...")
        response = eks_client.delete_nodegroup(clusterName=cluster_name, nodegroupName=nodegroup_name)
        nodegroup_info = response['nodegroup']
        print(f"Deletion initiated for node group: {nodegroup_info['nodegroupName']}")
        return nodegroup_info
    except ClientError as error:
        print(f"Error deleting node group: {error}")
        return str(error)

def delete_eks_cluster(cluster_name: str):
    """
    Deletes an EKS cluster.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Deleting EKS cluster '{cluster_name}'...")
        response = eks_client.delete_cluster(name=cluster_name)
        cluster_info = response['cluster']
        print(f"Deletion initiated for cluster: {cluster_info['name']}")
        return cluster_info
    except ClientError as error:
        print(f"Error deleting cluster: {error}")
        return str(error)

def describe_eks_cluster(cluster_name: str):
    """
    Describes an EKS cluster.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Describing EKS cluster '{cluster_name}'...")
        response = eks_client.describe_cluster(name=cluster_name)
        return response['cluster']
    except ClientError as error:
        print(f"Error describing cluster: {error}")
        return str(error)

def describe_eks_nodegroup(cluster_name: str, nodegroup_name: str):
    """
    Describes a managed node group in an EKS cluster.
    """
    eks_client = boto3.client('eks')
    try:
        print(f"Describing node group '{nodegroup_name}' in cluster '{cluster_name}'...")
        response = eks_client.describe_nodegroup(clusterName=cluster_name, nodegroupName=nodegroup_name)
        return response['nodegroup']
    except ClientError as error:
        print(f"Error describing node group: {error}")
        return str(error)
