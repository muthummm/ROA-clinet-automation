# ============================================================
# TEST CASE 5 - Agent onboarding (no sponsor, register a Standard Team as Team Leader)
#   License: Yes - I hold an active license, licensed in 2 states (Alabama + Alaska)
#   Sponsor: No | Team: Yes - Register my Team -> Standard Team -> Team Leader
#
# Sheet: test_cases/agent_onboarding_register_team.csv (TC_AO_001 ... TC_AO_072).
# Same pages as test case 3 plus:
#   TC_AO_028 ... TC_AO_043  team pages (flows/team_registration.py)
#   TC_AO_044                continue to Tax Information
#   TC_AO_045, TC_AO_046     'Tax Information Details' intro page
#   TC_AO_047 ... TC_AO_072  the remaining stages (numbers 15 higher than sheet 3)
# Called from tests/regression.py -> test_05_...
# ============================================================
from dummy_data import ACTIVE_MULTI_STATE_LICENSES, TEAM
from flows import onboarding_multi_state

ACTIVE_LICENSE = "I hold an active license"


def run(page, steps, tc):
    onboarding_multi_state.run(page, steps, tc, license_status=ACTIVE_LICENSE,
                               licenses=ACTIVE_MULTI_STATE_LICENSES, no_newly_licensed_tag=True, team=TEAM)
