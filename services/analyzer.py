def revision_prompt(analysis, correction):
    """Build the task prompt for Gemini."""
    return f"""
Revise the following analysis:
{analysis}

User clarification:
{correction}

Treat clarification as user-reported information.
Do not invent evidence IDs.
Explain what changed and why.
"""

def analysis_prompt(corrections=()):
    """Build the task prompt for Gemini."""
    return f"""
Accepted user clarifications (not independently verified): {list(corrections)}
Analyze the supplied yearly records.

Include:
1. Executive summary
2. Major achievements
3. Recurring patterns
4. Important turning points
5. Most demanding periods
6. Blind spots and improvement areas
7. Missing information and uncertainty

Cite evidence IDs for every finding.
Use clear headings and simple language.
"""

