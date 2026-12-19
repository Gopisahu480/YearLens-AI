from services.dashboard import workflow_status
from services.workflow import reset_workflow, accept_analysis, accept_plan
from services.security import redact_contacts, build_payload
import pytest

def test_initial_status():
    assert set(workflow_status({}).values()) == {'Not generated'}

def test_revision_invalidates_plan_status():
    state = {}; reset_workflow(state)
    accept_analysis(state, 'Analysis [E001]'); accept_plan(state, 'Plan')
    assert workflow_status(state)['plan'] == 'Ready'
    accept_analysis(state, 'Revised [E001]', 'Clarification')
    assert workflow_status(state)['analysis'] == 'Version 2'
    assert workflow_status(state)['plan'] == 'Not generated'

def test_stale_plan_not_ready():
    assert workflow_status({'analysis_version': 2, 'plan_version': 1, 'plan': 'old'})['plan'] == 'Not generated'

def test_story_review_status():
    assert workflow_status({'story': 'Draft'})['story'] == 'Ready for review'

def test_redacted_preview_keeps_evidence():
    assert redact_contacts([{'evidence_id':'E001','activity':'Email test@example.com'}]) == [{'evidence_id':'E001','activity':'Email [redacted email]'}]

def test_oversize_unicode_payload():
    with pytest.raises(ValueError):
        build_payload('अ'*110000, [])
