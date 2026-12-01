# ============================================================
# REGRESSION TEST CASES (main test cases only)
# Run all:        pytest tests/regression.py
# Run one:        pytest tests/regression.py -k test_01_onboarding_without_sponsor_and_team
# Create 3 users: pytest tests/regression.py --users 3
#
# The sub test cases (TC_AO_001 ... TC_AO_053) of each main test case are in flows/.
# Results (PASSED / FAILED / BLOCKED / SKIPPED) -> dashboard + reports/testcase_results.csv
# ============================================================
import pytest

from flows import (onboarding_active_license_multi_state, onboarding_multi_state, onboarding_register_team,
                   onboarding_register_team_admin, onboarding_tagged_sponsor, onboarding_without_sponsor_and_team)


# Test case 1: Onboarding without Sponsor and Team
@pytest.mark.title("Onboarding without Sponsor and Team")
@pytest.mark.testcases("agent_onboarding_happy_flow.csv")
def test_01_onboarding_without_sponsor_and_team(page, steps, tc):
    onboarding_without_sponsor_and_team.run(page, steps, tc)


# Test case 2: Agent onboarding (happy flow without tagged sponsor & Team) - licensed in Alabama + Alaska
@pytest.mark.title("Agent onboarding (happy flow without tagged sponsor & Team)")
@pytest.mark.testcases("agent_onboarding_multi_state.csv")
def test_02_onboarding_multi_state_without_sponsor_and_team(page, steps, tc):
    onboarding_multi_state.run(page, steps, tc)


# Test case 3: Agent onboarding (happy flow without tagged sponsor & Team) - active license in Alabama + Alaska
@pytest.mark.title("Agent onboarding (happy flow without tagged sponsor & Team) - Active license")
@pytest.mark.testcases("agent_onboarding_active_license_multi_state.csv")
def test_03_onboarding_active_license_without_sponsor_and_team(page, steps, tc):
    onboarding_active_license_multi_state.run(page, steps, tc)


# Test case 4: Agent onboarding (happy flow with tagged sponsor by own & no Team selected)
@pytest.mark.title("Agent onboarding (happy flow with tagged sponsor by own & no Team selected)")
@pytest.mark.testcases("agent_onboarding_tagged_sponsor.csv")
def test_04_onboarding_tagged_sponsor_no_team(page, steps, tc):
    onboarding_tagged_sponsor.run(page, steps, tc)


# Test case 5: Agent onboarding (no sponsor, register a Standard Team as Team Leader)
@pytest.mark.title("Agent onboarding (no sponsor, register a Standard Team as Team Leader)")
@pytest.mark.testcases("agent_onboarding_register_team.csv")
def test_05_onboarding_register_standard_team(page, steps, tc):
    onboarding_register_team.run(page, steps, tc)


# Test case 6: Agent onboarding (no sponsor, register a Standard Team as Team Admin)
@pytest.mark.title("Agent onboarding (no sponsor, register a Standard Team as Team Admin)")
@pytest.mark.testcases("agent_onboarding_register_team_admin.csv")
def test_06_onboarding_register_standard_team_admin(page, steps, tc):
    onboarding_register_team_admin.run(page, steps, tc)
