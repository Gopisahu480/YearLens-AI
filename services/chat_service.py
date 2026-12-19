def chat_prompt(messages, question):
    """Build the task prompt for Gemini."""
    return f"""
Answer the latest question using source evidence.

Conversation:
{messages[-8:]}

Latest question: {question}
"""

