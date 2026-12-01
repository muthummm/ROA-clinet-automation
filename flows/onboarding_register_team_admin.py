# ============================================================
# TEST CASE 6 - Agent onboarding (no sponsor, register a Standard Team as Team Admin)
#   License: Yes - I hold an active license, licensed in 2 states (Alabama + Alaska)
#   Sponsor: No | Team: Yes - Register my Team -> Standard Team -> Team Admin
#
# Sheet: test_cases/agent_onboarding_register_team_admin.csv (TC_AO_001 ... TC_AO_073).
# Same pages as test case 5 (flows/team_registration.py) with the role 'Team Admin':
#   TC_AO_039  selecting 'Team Admin' shows the Team Admin fields, prefilled with the agent's details
#   TC_AO_040  register the team as Team Admin -> confirm popup
#   TC_AO_041 ... TC_AO_073  one number higher than test case 5
# Called from tests/regression.py -> test_06_...
# ============================================================
from dummy_data import ACTIVE_MULTI_STATE_LICENSES, TEAM_ADMIN
from flows import onboarding_multi_state

ACTIVE_LICENSE = "I hold an active license"


def run(page, steps, tc):
    onboarding_multi_state.run(page, steps, tc, license_status=ACTIVE_LICENSE,
                               licenses=ACTIVE_MULTI_STATE_LICENSES, no_newly_licensed_tag=True, team=TEAM_ADMIN)
