def plan_prompt(analysis):
    """Build the task prompt for Gemini."""
    return f"""
Create a realistic next-year action plan.

Current analysis:
{analysis}

Include:
- Five measurable goals
- Quarterly milestones
- Practical weekly habits
- Success indicators
- Evidence-based reasons for each goal

Clearly label recommendations as suggestions.
"""

