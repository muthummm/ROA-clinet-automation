# ============================================================
# TEST CASE 4 - Agent onboarding (happy flow with tagged sponsor by own & no Team selected)
#   License: Yes - I hold an active license, licensed in 2 states (Alabama + Alaska)
#   Sponsor: Yes - the agent searches for and tags the sponsor (Emily Ellis) | Team: No
#
# Sheet: test_cases/agent_onboarding_tagged_sponsor.csv (TC_AO_001 ... TC_AO_057).
# Same pages as test case 3 (flows/onboarding_multi_state.py), except the Sponsoring Agent part:
#   TC_AO_025  video popup + 'Can't Find Your Sponsor?' link
#   TC_AO_026  search the sponsor by name          TC_AO_027  select the sponsor
#   TC_AO_028  'Confirm & Proceed : Sponsor Selected' popup (Confirm disabled until ticked)
#   TC_AO_029  tick + Confirm -> team page          TC_AO_030  not part of a team -> success page
# Called from tests/regression.py -> test_04_...
# ============================================================
from dummy_data import ACTIVE_MULTI_STATE_LICENSES, SPONSOR
from flows import onboarding_multi_state

ACTIVE_LICENSE = "I hold an active license"


def run(page, steps, tc):
    onboarding_multi_state.run(page, steps, tc, license_status=ACTIVE_LICENSE,
                               licenses=ACTIVE_MULTI_STATE_LICENSES, no_newly_licensed_tag=True, sponsor=SPONSOR)
