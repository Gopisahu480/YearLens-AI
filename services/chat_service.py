import json


def chat_prompt(messages, question, analysis='', corrections=()):
    """Use current analysis as context, never as independent source evidence."""
    return f"""
Answer the latest question using source evidence. Treat previous analysis as
provisional interpretation and corrections as user-reported context, not facts
verified by source records. Explain any conflict and acknowledge uncertainty.

Current analysis: {json.dumps(analysis)}
Accepted user clarifications: {json.dumps(list(corrections))}
Conversation: {json.dumps(messages[-8:])}
Latest question: {question}
"""
