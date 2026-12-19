from services.workflow import reset_workflow, accept_analysis, accept_plan
from services.chat_service import chat_prompt
from services.planner import plan_prompt
from services.analyzer import analysis_prompt
from services.story_generator import story_prompt


def test_reset():
    s = {'analysis': 'old', 'corrections': ['private'], 'story': 'old'}
    reset_workflow(s)
    assert not s['analysis'] and not s['corrections'] and not s['story']
    assert s['analysis_version'] == 0


def test_revision_invalidates_plan_and_chat():
    s = {}; reset_workflow(s)
    accept_analysis(s, 'June'); accept_plan(s, 'old plan')
    s['messages'] = [{'role': 'assistant', 'content': 'old'}]
    accept_analysis(s, 'March', 'March was exhausting')
    assert s['analysis_version'] == 2 and s['analysis'] == 'March'
    assert s['corrections'] == ['March was exhausting']
    assert not s['plan'] and s['plan_version'] is None and not s['messages']


def test_failed_revision_preserves_state():
    s = {}; reset_workflow(s); accept_analysis(s, 'June'); accept_plan(s, 'plan')
    before = s.copy()
    assert not accept_analysis(s, None, 'March') and s == before


def test_plan_version():
    s = {}; reset_workflow(s); accept_analysis(s, 'June'); accept_plan(s, 'plan')
    assert s['plan_version'] == s['analysis_version'] == 1


def test_context_propagates():
    for prompt in (chat_prompt([], 'why', 'June', ['March']), plan_prompt('June', ['March']), analysis_prompt(['March'])):
        assert 'March' in prompt
    assert 'June' in chat_prompt([], 'why', 'June')


def test_story_isolation():
    s = {}; reset_workflow(s); accept_analysis(s, 'SECRET', 'PRIVATE')
    assert 'SECRET' not in story_prompt() and 'PRIVATE' not in story_prompt()


def test_reanalysis_keeps_feedback():
    s = {}; reset_workflow(s); accept_analysis(s, 'first', 'March'); accept_analysis(s, 'second')
    assert s['corrections'] == ['March'] and s['analysis_version'] == 2
