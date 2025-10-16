
# SpinCLI

A command-line interface to manage cloud infrastructure using natural language, powered by Google Gemini.

---

## Prerequisites

Before using SpinCLI, you must have the following configured in your environment:

1.  **Python 3.8+**
2.  **AWS Credentials**: Your AWS credentials must be configured so that `boto3` can authenticate. The recommended way is to use the AWS CLI:
    ```bash
    aws configure
    ```

## Installation

1.  Clone this repository.
2.  Install the CLI by running the following command from the root of the project directory (`spin_project`):

    ```bash
    pip install .
    ```
    This will install all necessary dependencies and the `spin` command.

## Configuration

SpinCLI requires a Google API key to interact with the Gemini model. 

Set the following environment variable in your shell:

```bash
export GOOGLE_API_KEY="your-google-api-key"
```

## Usage

Once installed and configured, you can use the `spin` command followed by a prompt in plain English.

### Example: Building a Lambda

```bash
spin "build a lambda named my-first-spin-lambda from the source file /path/to/your/handler.py with the role arn:aws:iam::123456789012:role/your-lambda-role"
```

The CLI will parse your request, confirm the tool call, and execute the infrastructure change.
