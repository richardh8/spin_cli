
import argparse
import os
import sys
import json
import inspect
import google.generativeai as genai
from . import tools

LOGO = r"""
███████╗██████╗ ██╗███╗   ██╗   ███████╗██╗     ██╗
██╔════╝██╔══██╗██║████╗  ██║   ██╔════╝██║     ██║
███████╗██████╔╝██║██╔██╗ ██║   ██║     ██║     ██║
╚════██║██╔═══╝ ██║██║╚██╗██║   ██║     ██║     ██║
███████║██║     ██║██║ ╚████║██╗███████╗███████╗██║
╚══════╝╚═╝     ╚═╝╚═╝  ╚═══╝╚═╝╚══════╝╚══════╝╚═╝
"""

HELP_LINES = [
    "SpinCLI: Control your infrastructure with natural language.",
    "",
    "Usage:",
    "  spin \"<your prompt in plain English>\"",
    "  spin help",
    "",
    "Suggested Prompts:",
    "",
    "  --- Lambda ---",
    "  * \"build a lambda named my-function from ./src/handler.py with role <role-arn>\"",
    "  * \"describe the lambda my-function\"",
    "  * \"update the code for lambda my-function from ./src/new_handler.py\"",
    "  * \"delete the lambda my-function\"",
    "",
    "  --- SQS ---",
    "  * \"create an sqs queue named my-queue\"",
    "  * \"get the url for the sqs queue my-queue\"",
    "  * \"delete the sqs queue with url <queue-url>\"",
    "",
    "  --- Lambda + SQS Integration ---",
    "  * \"get the arn for the sqs queue my-queue\"",
    "  * \"create a lambda event source mapping for function my-function with event source arn <queue-arn>\"",
    "  * \"delete the lambda event source mapping with uuid <mapping-uuid>\"",
    "",
    "  --- EKS ---",
    "  * \"create an EKS cluster role named MyEKSClusterRole\"",
    "  * \"create an EKS node role named MyEKSNodeRole\"",
    "  * \"create an EKS cluster named my-cluster using role <cluster-role-arn> and subnets [\"subnet-123\", \"subnet-456\"]\"",
    "  * \"create an EKS nodegroup named my-nodes for cluster my-cluster with node role <node-role-arn> and subnets [\"subnet-123\"]\"",
    "  * \"describe the EKS cluster my-cluster\"",
    "  * \"scale the nodegroup 'my-nodes' in cluster 'my-cluster' to a minimum of 2 and maximum of 5 instances\"",
    "  * \"delete the nodegroup 'my-nodes' from cluster 'my-cluster'\"",
    "  * \"delete the EKS cluster my-cluster\"",
]

def show_help():
    print(LOGO)
    for line in HELP_LINES:
        print(line)

def cli():
    """The main CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Spin CLI: Control your infrastructure with natural language.", add_help=False)
    parser.add_argument("prompt", nargs='?', default="", help="The natural language prompt describing the infrastructure task.")
    args = parser.parse_args()

    if not args.prompt or args.prompt.lower() == 'help':
        show_help()
        sys.exit(0)

    print(LOGO)

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY environment variable not set.")
        sys.exit(1)

    genai.configure(api_key=api_key)

    available_tools = {name: func for name, func in inspect.getmembers(tools, inspect.isfunction)}
    print(f"Discovered {len(available_tools)} tools: {list(available_tools.keys())}")
    
    model = genai.GenerativeModel(
        model_name='gemini-1.5-flash', 
        tools=list(available_tools.values())
    )
    chat = model.start_chat()

    print(f"\n▶ Sending prompt to Gemini: '{args.prompt}'...")
    response = chat.send_message(args.prompt)
    
    try:
        function_call = response.candidates[0].content.parts[0].function_call
        tool_name = function_call.name
        tool_args = {key: value for key, value in function_call.args.items()}

        if tool_name in available_tools:
            print(f"\n✅ Gemini requested to call tool: '{tool_name}' with arguments: {json.dumps(tool_args)}")
            print("\n⌛ Executing...\n")
            
            tool_function = available_tools[tool_name]
            result = tool_function(**tool_args)
            
            print("\n✨ Execution Result:")
            print(result)
        else:
            print(f"Error: Tool '{tool_name}' not found.")

    except (AttributeError, IndexError):
        if response.prompt_feedback.block_reason:
            print(f"\n❌ Prompt blocked: {response.prompt_feedback.block_reason.name}")
        else:
            print("\n❌ Gemini did not request a tool call. Response:")
            print(response.text)

if __name__ == '__main__':
    cli()
