
import json
from unittest.mock import MagicMock, patch
from spin_cli import tools
import pytest
from botocore.exceptions import ClientError

# --- Tests for Lambda CRUD ---
def test_build_lambda_success(mocker):
    """Tests the successful creation of a Lambda function."""
    mocker.patch("zipfile.ZipFile")
    mocker.patch("builtins.open", mocker.mock_open(read_data=b'zipdata'))
    mock_os = mocker.patch("spin_cli.tools.os")
    mock_lambda_client = MagicMock()
    mock_lambda_client.create_function.return_value = {
        'FunctionName': 'test-lambda',
        'FunctionArn': 'arn:aws:lambda:us-west-2:123456789012:function/test-lambda'
    }
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    result = tools.build_lambda(
        function_name='test-lambda',
        source_file='src/handler.py',
        role_arn='arn:aws:iam::123456789012:role/lambda-role'
    )

    mock_os.path.basename.assert_called_with('src/handler.py')
    mock_lambda_client.create_function.assert_called_once()
    assert result['FunctionName'] == 'test-lambda'
    mock_os.remove.assert_called_once_with("test-lambda.zip")

def test_describe_lambda_success(mocker):
    """Tests the successful description of a Lambda function."""
    mock_lambda_client = MagicMock()
    mock_lambda_client.get_function.return_value = {
        'Configuration': {'FunctionName': 'test-lambda', 'Runtime': 'python3.9'}
    }
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    result = tools.describe_lambda(function_name='test-lambda')

    mock_lambda_client.get_function.assert_called_once_with(FunctionName='test-lambda')
    assert result['Runtime'] == 'python3.9'

def test_update_lambda_code_success(mocker):
    """Tests the successful code update of a Lambda function."""
    mocker.patch("zipfile.ZipFile")
    mocker.patch("builtins.open", mocker.mock_open(read_data=b'zipdata'))
    mock_os = mocker.patch("spin_cli.tools.os")
    mock_lambda_client = MagicMock()
    mock_lambda_client.update_function_code.return_value = {'FunctionName': 'test-lambda'}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    tools.update_lambda_code(function_name='test-lambda', source_file='src/new_handler.py')

    mock_lambda_client.update_function_code.assert_called_once()
    mock_os.remove.assert_called_once_with("test-lambda.zip")

def test_delete_lambda_success(mocker):
    """Tests the successful deletion of a Lambda function."""
    mock_lambda_client = MagicMock()
    mock_lambda_client.delete_function.return_value = {'ResponseMetadata': {'HTTPStatusCode': 204}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    tools.delete_lambda(function_name='test-lambda')

    mock_lambda_client.delete_function.assert_called_once_with(FunctionName='test-lambda')

# --- Tests for SQS ---
def test_create_sqs_queue_success(mocker):
    """Tests the successful creation of an SQS queue."""
    mock_sqs_client = MagicMock()
    mock_sqs_client.create_queue.return_value = {'QueueUrl': 'https://sqs.us-west-2.amazonaws.com/123456789012/test-queue'}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_sqs_client)

    result = tools.create_sqs_queue(queue_name='test-queue')

    mock_sqs_client.create_queue.assert_called_once_with(QueueName='test-queue')
    assert result['QueueUrl']

def test_get_sqs_queue_url_success(mocker):
    """Tests successfully getting an SQS queue URL."""
    mock_sqs_client = MagicMock()
    mock_sqs_client.get_queue_url.return_value = {'QueueUrl': 'https://sqs.us-west-2.amazonaws.com/123456789012/test-queue'}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_sqs_client)

    result = tools.get_sqs_queue_url(queue_name='test-queue')

    mock_sqs_client.get_queue_url.assert_called_once_with(QueueName='test-queue')
    assert result == 'https://sqs.us-west-2.amazonaws.com/123456789012/test-queue'

def test_get_sqs_queue_arn_success(mocker):
    """Tests successfully getting an SQS queue ARN."""
    mock_sqs_client = MagicMock()
    mock_sqs_client.get_queue_attributes.return_value = {'Attributes': {'QueueArn': 'arn:aws:sqs:us-west-2:123456789012:test-queue'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_sqs_client)

    result = tools.get_sqs_queue_arn(queue_url='https://sqs.us-west-2.amazonaws.com/123456789012/test-queue')

    mock_sqs_client.get_queue_attributes.assert_called_once_with(QueueUrl='https://sqs.us-west-2.amazonaws.com/123456789012/test-queue', AttributeNames=['QueueArn'])
    assert result == 'arn:aws:sqs:us-west-2:123456789012:test-queue'

def test_delete_sqs_queue_success(mocker):
    """Tests the successful deletion of an SQS queue."""
    mock_sqs_client = MagicMock()
    mock_sqs_client.delete_queue.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_sqs_client)

    queue_url = 'https://sqs.us-west-2.amazonaws.com/123456789012/test-queue'
    tools.delete_sqs_queue(queue_url=queue_url)

    mock_sqs_client.delete_queue.assert_called_once_with(QueueUrl=queue_url)

# --- Tests for Lambda Event Source Mappings ---
def test_create_lambda_event_source_mapping_success(mocker):
    """Tests creating a Lambda event source mapping."""
    mock_lambda_client = MagicMock()
    mock_lambda_client.create_event_source_mapping.return_value = {'UUID': 'some-uuid'}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    result = tools.create_lambda_event_source_mapping(function_name='test-lambda', event_source_arn='arn:aws:sqs:us-west-2:123456789012:test-queue')

    mock_lambda_client.create_event_source_mapping.assert_called_once_with(FunctionName='test-lambda', EventSourceArn='arn:aws:sqs:us-west-2:123456789012:test-queue', Enabled=True)
    assert result['UUID'] == 'some-uuid'

def test_delete_lambda_event_source_mapping_success(mocker):
    """Tests deleting a Lambda event source mapping."""
    mock_lambda_client = MagicMock()
    mock_lambda_client.delete_event_source_mapping.return_value = {'ResponseMetadata': {'HTTPStatusCode': 202}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_lambda_client)

    tools.delete_lambda_event_source_mapping(uuid='some-uuid')

    mock_lambda_client.delete_event_source_mapping.assert_called_once_with(UUID='some-uuid')

# --- Tests for EKS IAM Roles ---
def test_create_eks_cluster_role_success(mocker):
    """Tests the successful creation of an EKS cluster role."""
    mock_iam_client = MagicMock()
    mock_iam_client.create_role.return_value = {'Role': {'Arn': 'arn:aws:iam::123456789012:role/TestClusterRole'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_iam_client)
    mocker.patch('spin_cli.tools.time.sleep')

    result = tools.create_eks_cluster_role(role_name='TestClusterRole')

    mock_iam_client.create_role.assert_called_once()
    mock_iam_client.attach_role_policy.assert_called_once_with(RoleName='TestClusterRole', PolicyArn='arn:aws:iam::aws:policy/AmazonEKSClusterPolicy')
    assert result['role_arn'] == 'arn:aws:iam::123456789012:role/TestClusterRole'

def test_create_eks_cluster_role_already_exists(mocker):
    """Tests the behavior when the cluster role already exists."""
    error_response = {'Error': {'Code': 'EntityAlreadyExists', 'Message': 'Role already exists'}}
    mock_iam_client = MagicMock()
    mock_iam_client.create_role.side_effect = ClientError(error_response, 'CreateRole')
    mock_iam_client.get_role.return_value = {'Role': {'Arn': 'arn:aws:iam::123456789012:role/ExistingRole'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_iam_client)

    result = tools.create_eks_cluster_role(role_name='ExistingRole')

    mock_iam_client.create_role.assert_called_once()
    mock_iam_client.get_role.assert_called_once_with(RoleName='ExistingRole')
    assert result['status'] == 'already_exists'

def test_create_eks_node_role_success(mocker):
    """Tests the successful creation of an EKS node role."""
    mock_iam_client = MagicMock()
    mock_iam_client.create_role.return_value = {'Role': {'Arn': 'arn:aws:iam::123456789012:role/TestNodeRole'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_iam_client)
    mocker.patch('spin_cli.tools.time.sleep')

    result = tools.create_eks_node_role(role_name='TestNodeRole')

    mock_iam_client.create_role.assert_called_once()
    assert mock_iam_client.attach_role_policy.call_count == 3
    assert result['role_arn'] == 'arn:aws:iam::123456789012:role/TestNodeRole'

def test_create_eks_node_role_already_exists(mocker):
    """Tests the behavior when the node role already exists."""
    error_response = {'Error': {'Code': 'EntityAlreadyExists', 'Message': 'Role already exists'}}
    mock_iam_client = MagicMock()
    mock_iam_client.create_role.side_effect = ClientError(error_response, 'CreateRole')
    mock_iam_client.get_role.return_value = {'Role': {'Arn': 'arn:aws:iam::123456789012:role/ExistingNodeRole'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_iam_client)

    result = tools.create_eks_node_role(role_name='ExistingNodeRole')

    mock_iam_client.create_role.assert_called_once()
    mock_iam_client.get_role.assert_called_once_with(RoleName='ExistingNodeRole')
    assert result['status'] == 'already_exists'

# --- Tests for EKS Cluster ---
def test_create_eks_cluster_success(mocker):
    """Tests the successful creation of an EKS cluster."""
    mock_eks_client = MagicMock()
    mock_eks_client.create_cluster.return_value = {'cluster': {'name': 'test-cluster', 'arn': 'arn:aws:eks:us-west-2:123456789012:cluster/test-cluster'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.create_eks_cluster(cluster_name='test-cluster', role_arn='arn:aws:iam::123456789012:role/TestClusterRole', subnet_ids=['subnet-123', 'subnet-456'])

    mock_eks_client.create_cluster.assert_called_once()
    assert result['name'] == 'test-cluster'

def test_create_eks_cluster_already_exists(mocker):
    """Tests the behavior when the EKS cluster already exists."""
    error_response = {'Error': {'Code': 'ResourceInUseException', 'Message': 'Cluster already exists'}}
    mock_eks_client = MagicMock()
    mock_eks_client.create_cluster.side_effect = ClientError(error_response, 'CreateCluster')
    mock_eks_client.describe_cluster.return_value = {'cluster': {'name': 'existing-cluster'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.create_eks_cluster(cluster_name='existing-cluster', role_arn='some_arn', subnet_ids=['some_subnet'])

    mock_eks_client.create_cluster.assert_called_once()
    mock_eks_client.describe_cluster.assert_called_once_with(name='existing-cluster')
    assert result['status'] == 'already_exists'

def test_describe_eks_cluster_success(mocker):
    """Tests the successful description of an EKS cluster."""
    mock_eks_client = MagicMock()
    mock_eks_client.describe_cluster.return_value = {'cluster': {'name': 'test-cluster', 'status': 'ACTIVE'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.describe_eks_cluster(cluster_name='test-cluster')

    mock_eks_client.describe_cluster.assert_called_once_with(name='test-cluster')
    assert result['status'] == 'ACTIVE'

def test_delete_eks_cluster_success(mocker):
    """Tests the successful deletion of an EKS cluster."""
    mock_eks_client = MagicMock()
    mock_eks_client.delete_cluster.return_value = {'cluster': {'name': 'test-cluster'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.delete_eks_cluster(cluster_name='test-cluster')

    mock_eks_client.delete_cluster.assert_called_once_with(name='test-cluster')
    assert result['name'] == 'test-cluster'

# --- Tests for EKS Node Group ---
def test_create_eks_nodegroup_success(mocker):
    """Tests the successful creation of an EKS node group."""
    mock_eks_client = MagicMock()
    mock_eks_client.create_nodegroup.return_value = {
        'nodegroup': {'nodegroupName': 'test-nodegroup', 'nodegroupArn': 'arn:aws:eks:us-west-2:123456789012:nodegroup/test-cluster/test-nodegroup/uuid'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.create_eks_nodegroup(cluster_name='test-cluster', nodegroup_name='test-nodegroup', node_role_arn='arn:aws:iam::123456789012:role/TestNodeRole', subnet_ids=['subnet-123', 'subnet-456'])

    mock_eks_client.create_nodegroup.assert_called_once()
    assert result['nodegroupName'] == 'test-nodegroup'

def test_describe_eks_nodegroup_success(mocker):
    """Tests the successful description of an EKS node group."""
    mock_eks_client = MagicMock()
    mock_eks_client.describe_nodegroup.return_value = {'nodegroup': {'nodegroupName': 'test-nodegroup', 'status': 'ACTIVE'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.describe_eks_nodegroup(cluster_name='test-cluster', nodegroup_name='test-nodegroup')

    mock_eks_client.describe_nodegroup.assert_called_once_with(clusterName='test-cluster', nodegroupName='test-nodegroup')
    assert result['status'] == 'ACTIVE'

def test_update_nodegroup_scaling_success(mocker):
    """Tests the successful update of a nodegroup's scaling config."""
    mock_eks_client = MagicMock()
    mock_eks_client.update_nodegroup_config.return_value = {'update': {'id': 'some-update-id'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.update_nodegroup_scaling(cluster_name='test-cluster', nodegroup_name='test-nodegroup', min_size=2, max_size=5, desired_size=3)

    mock_eks_client.update_nodegroup_config.assert_called_once()
    assert result['id'] == 'some-update-id'

def test_delete_eks_nodegroup_success(mocker):
    """Tests the successful deletion of an EKS node group."""
    mock_eks_client = MagicMock()
    mock_eks_client.delete_nodegroup.return_value = {'nodegroup': {'nodegroupName': 'test-nodegroup'}}
    mocker.patch('spin_cli.tools.boto3.client', return_value=mock_eks_client)

    result = tools.delete_eks_nodegroup(cluster_name='test-cluster', nodegroup_name='test-nodegroup')

    mock_eks_client.delete_nodegroup.assert_called_once_with(clusterName='test-cluster', nodegroupName='test-nodegroup')
    assert result['nodegroupName'] == 'test-nodegroup'
