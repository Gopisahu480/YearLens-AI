"""Small, deterministic dashboard helpers."""
def workflow_status(state):
    version = state.get('analysis_version', 0)
    return {
        'analysis': f'Version {version}' if state.get('analysis') else 'Not generated',
        'plan': 'Ready' if state.get('plan') and state.get('plan_version') == version else 'Not generated',
        'story': 'Ready for review' if state.get('story') else 'Not generated',
    }
