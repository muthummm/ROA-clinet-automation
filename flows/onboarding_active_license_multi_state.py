# ============================================================
# TEST CASE 3 - Agent onboarding (happy flow without tagged sponsor & Team) - Active license
#   License: Yes - I hold an active license, licensed in 2 states (Alabama + Alaska)
#   Sponsor: No | Team: No
#
# Sheet: test_cases/agent_onboarding_active_license_multi_state.csv (TC_AO_001 ... TC_AO_057).
# Same pages as test case 2 (flows/onboarding_multi_state.py), with these differences:
#   TC_AO_015  'I hold an active license' is selected
#   TC_AO_019  license data of this sheet (DUMMY-LIC-000000 / DUMMY-LIC-033000)
#   TC_AO_054  the license cards must NOT show the 'Newly Licensed' tag
# Called from tests/regression.py -> test_03_...
# ============================================================
from dummy_data import ACTIVE_MULTI_STATE_LICENSES
from flows import onboarding_multi_state

ACTIVE_LICENSE = "I hold an active license"


def run(page, steps, tc):
    onboarding_multi_state.run(page, steps, tc, license_status=ACTIVE_LICENSE,
                               licenses=ACTIVE_MULTI_STATE_LICENSES, no_newly_licensed_tag=True)
