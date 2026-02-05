#!/usr/bin/env python3

from strands import Agent
from strands_tools import retrieve
import os
from dotenv import load_dotenv

MODEL_ID = os.getenv("KB_MODEL_ID", "us.anthropic.claude-3-7-sonnet-20250219-v1:0")

# Load environment variables
load_dotenv()

def create_knowledge_base_agent():
    """Create agent that can retrieve information from Amazon Bedrock Knowledge Bases"""
    
    agent = Agent(
        model=MODEL_ID,
        tools=[retrieve],
        system_prompt="""You are a knowledge retrieval agent that can search and retrieve information from Amazon Bedrock Knowledge Bases.

When users ask questions:
1. Use the retrieve tool to search for relevant information
2. Set appropriate score thresholds (0.7+ for specific queries, 0.4+ for general searches)
3. Limit results to 5-10 most relevant items
4. Summarize and present the retrieved information clearly
5. Include source information when available

Available parameters for retrieve tool:
- text: The search query
- numberOfResults: Max results (default: 5)
- score: Minimum relevance score (0.0-1.0, default: 0.4)
- knowledgeBaseId: Specific KB ID (uses environment default if not specified)
- region: AWS region (uses environment default if not specified)

Environment configuration:
- KNOWLEDGE_BASE_ID: Default knowledge base to search
- AWS_REGION: Default AWS region
- MIN_SCORE: Default minimum score threshold"""
    )
    
    return agent

def query_knowledge_base(question: str):
    """Query the knowledge base with a specific question"""
    agent = create_knowledge_base_agent()
    response = agent(question)
    return response

if __name__ == "__main__":
    # Example usage
    agent = create_knowledge_base_agent()
    
    # Interactive mode
    print("[INFO] Knowledge Base Retrieval Agent")
    print("[INFO] Ask questions to search the knowledge base. Type 'quit' to exit.")
    
    while True:
        question = input("\nQuestion: ")
        if question.lower() in ['quit', 'exit', 'q']:
            break
        
        try:
            response = agent(question)
            print(f"\nResponse: {response}")
        except Exception as e:
            print(f"[ERROR] {e}")
