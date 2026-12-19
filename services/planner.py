def plan_prompt(analysis, corrections=()):
    """Build the task prompt for Gemini."""
    return f"""
Create a realistic next-year action plan.

Current analysis:
{analysis}

Accepted user clarifications (subjective context, not source evidence):
{list(corrections)}
Use these to tailor goals without inventing facts.

Include:
- Five measurable goals
- Quarterly milestones
- Practical weekly habits
- Success indicators
- Evidence-based reasons for each goal

Clearly label recommendations as suggestions.
"""

