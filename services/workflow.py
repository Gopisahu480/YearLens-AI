"""Session-local workflow transitions, independent of Streamlit."""

def reset_workflow(state):
    state.update(analysis='', plan='', story='', messages=[], corrections=[], analysis_version=0, plan_version=None)


def accept_analysis(state, result, correction=None):
    """Commit only a successful analysis; invalidate dependent outputs."""
    if not result or not result.strip():
        return False
    state['analysis'] = result
    state['analysis_version'] = state.get('analysis_version', 0) + 1
    if correction and correction.strip():
        state['corrections'] = [*state.get('corrections', []), correction.strip()]
    state['plan'] = ''
    state['plan_version'] = None
    # Old assistant answers may contradict the revised analysis.
    state['messages'] = []
    return True


def accept_plan(state, result):
    if not result or not result.strip():
        return False
    state['plan'] = result
    state['plan_version'] = state.get('analysis_version', 0)
    return True
