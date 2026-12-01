# ============================================================
# TEST CASE 2 - Agent onboarding (happy flow without tagged sponsor & Team)
#   License: Yes - newly licensed WITH license number, licensed in 2 states (Alabama + Alaska)
#   Sponsor: No | Team: No
#
# All sub test cases of the sheet test_cases/agent_onboarding_multi_state.csv (TC_AO_001 ... TC_AO_057):
#   every  `with tc("TC_AO_0xx"):`  block = one row of the sheet,
#   every  tc.step(...) / tc.see(...) / tc.check(...)  = one sub-case on the dashboard.
# Stages that are the same as test case 1 come from flows/common.py
#   (shift=4: this sheet numbers those test cases 4 higher than sheet 1).
# Called from tests/regression.py -> test_02_...
# ============================================================
import datetime as dt
import re

from dummy_data import (ADDRESS, EMERGENCY_CONTACT, MULTI_STATE_BOARDS, MULTI_STATE_LICENSES, PREFERRED_NAME,
                        PROFESSIONAL, new_user)
from flows.common import (agent_tools, check_app_store_links, create_account, pay_and_checkout,
                          roa_continue_to_tax, roa_email, roa_formal_and_experience, roa_formal_to_success,
                          roa_no_sponsor, roa_personal_details, roa_sponsor_video, sign_ica, tax_information,
                          tid)
from flows.team_registration import register_standard_team, tax_intro
from pages.roa_application_page import RoaApplicationPage
from pages.transfer_license_page import TransferLicensePage

SHIFT = 4                                         # TC numbers after the license pages are 4 higher than sheet 1
STATES = [lic["state"] for lic in MULTI_STATE_LICENSES]
DISABLED_INSTRUCTIONS_OK = {"Alaska"}     # confirmed: a disabled Alaska instructions button is expected


NEWLY_LICENSED_WITH_NUMBER = "I am a newly licensed agent (I have my license number)"


def run(page, steps, tc, license_status=NEWLY_LICENSED_WITH_NUMBER, licenses=MULTI_STATE_LICENSES,
        no_newly_licensed_tag=False, sponsor=None, team=None):
    """Run every stage of the onboarding with a new user, then fail if any test case failed.
    license_status = option picked on the License Status page, licenses = primary + additional licenses,
    no_newly_licensed_tag = also check that the Transfer License cards do NOT show a 'Newly Licensed' tag,
    sponsor = agent to search for and tag as sponsor (None = continue without a sponsor),
    team = team to register as Team Leader (None = not part of a team). Registering a team adds 15
    test cases to the sheet (team pages + tax intro page), so the later TC numbers move up."""
    user = new_user()
    user["license_status"] = license_status
    user["sponsor"] = sponsor
    user["team"] = {**team, "name": f"{team['name']} {user['phone_number'][-4:]}"} if team else None
    extra = (16 if team.get("role") == "admin" else 15) if team else 0   # team pages add 15 (Team Admin: 16)
    later = SHIFT + extra                            # shift of the stages after the ROA Application
    # a license number can be registered only once -> sheet number + this user's phone suffix (new every run)
    user["licenses"] = [{**lic, "number": f"{lic['number']}-{user['phone_number'][-4:]}"} for lic in licenses]
    steps.user = user                              # saved to created_users.csv
    print("User:", user["full_name"], "|", user["email"], "|", user["phone_number"])

    with steps("Create an Account"):
        create_account(page, tc, user)
    with steps("ROA Application"):
        roa_application(page, tc, user)
    with steps("Tax Information"):
        if team:
            tax_intro(page, tc)                                       # TC_AO_045, TC_AO_046
        tax_information(page, tc, user, shift=later)
    with steps("Sign Your ICA"):
        sign_ica(page, tc, user, shift=later)
    with steps("Customize Agent Tools"):
        agent_tools(page, tc, shift=later)
    with steps("Pay & Checkout"):
        pay_and_checkout(page, tc, user, shift=later)
    with steps("Setup Your ROA Email"):
        roa_email(page, tc, user, shift=later)
    with steps("Transfer License"):
        transfer_license(page, tc, user, no_newly_licensed_tag, tshift=extra)

    failed = tc.failed_ids()
    assert not failed, f"{len(failed)} test case(s) failed: {', '.join(failed)}"


def date_from_today(days):
    return (dt.date.today() + dt.timedelta(days=days)).strftime("%m/%d/%Y")


# ============================================================
# Stage 2 - ROA Application
# ============================================================
def roa_application(page, tc, user):
    roa = RoaApplicationPage(page)
    roa_personal_details(page, tc, user, roa)                    # TC_AO_008 ... TC_AO_014

    with tc("TC_AO_015"):
        with tc.step(f"Select '{user['license_status']}'"):
            page.wait_for_timeout(1000)
            roa.choose_radio(user["license_status"])
        page.wait_for_timeout(500)
        tc.check(not page.get_by_text("Expected License Issuance Date").is_visible(),
                 "No issuance date field for this option", "'Expected License Issuance Date' is shown")
        with tc.step("Click 'Next'"):
            roa.answer_radio("/license-status", user["license_status"])
        tc.on_page("/licensed-in-multiple-states", "'Are you licensed in multiple states?' page opens")
        tc.progress(30)

    with tc("TC_AO_016"):
        tc.see("Are you licensed in multiple states?", "more than one state", "Yes", "No", "Back", "Next")

    with tc("TC_AO_017"):
        with tc.step("Select 'Yes', click 'Next'"):
            roa.answer_radio("/licensed-in-multiple-states", "Yes")
        tc.on_page("/licensed-details", "Real Estate License Details page opens")
        tc.progress(35)

    with tc("TC_AO_018"):
        tc.see("Real Estate License Details", "Primary State", "What type of license is it?", "License Number",
               "Expiration Date", "When do you plan to transfer this license?", "Additional Licenses",
               "Add Additional License")
        for i, part in enumerate(["Primary", "Additional"]):
            tc.see_element(roa.input(f"licenses.{i}.license_no"), f"{part} License Number field")
        dates = page.locator("input[placeholder='MM/DD/YYYY']").count()
        tc.check(dates == 4, "Expiration + transfer date for both licenses (4 date fields)", f"{dates} date fields")

    with tc("TC_AO_019"):
        text = "; ".join(f"{lic['state']} {lic['type']} #{lic['number']}" for lic in user["licenses"])
        with tc.step(f"Enter licenses ({text}) with expiration + transfer dates, click 'Next'"):
            roa.fill_and_next(lambda: roa.fill_license_details(user["licenses"]))
        tc.on_page("/real-estate-boards", "Real Estate Boards page opens")
        tc.progress(40)

    with tc("TC_AO_020"):
        for state in STATES:
            tc.see(f"Which Real Estate Board(s) are you a member of in {state}?",
                   f"Which MLS(s) are you a member of in {state}?",
                   re.compile(rf"Can.t find your Board in {state}"), re.compile(rf"Can.t find your MLS\(s\) in {state}"))
        tc.see("How to Verify Your MLS")
        boxes = page.locator("input[role='combobox']").count()
        tc.check(boxes == 2 * len(STATES), f"Board + MLS dropdown for each state ({2 * len(STATES)})",
                 f"{boxes} dropdowns")

    with tc("TC_AO_021"):
        alaska = MULTI_STATE_BOARDS["Alaska"]
        with tc.step(f"Select Alaska Board '{alaska['board']}' (not active with ROA)"):
            # the page loads its saved data a moment after it opens and would wipe our choices
            roa.wait_until_ready(15_000)
            page.wait_for_timeout(700)
            roa.select_board_option(2, alaska["board"])
        with tc.step(f"Select Alaska MLS '{alaska['mls']}' (not active with ROA)"):
            roa.select_board_option(3, alaska["mls"])
            settle_boards(roa, states=["Alaska"])           # a late page refresh can wipe a choice
        tc.see(alaska["board"], alaska["mls"], "is not currently active with ROA", "You can continue signing up")
        warnings = page.get_by_text("is not currently active with ROA").count()
        tc.check(warnings >= 2, "Warning under the Board and under the MLS", f"{warnings} warning(s)")
        tc.see(re.compile("ROA Support", re.I))

    with tc("TC_AO_022"):
        alabama = MULTI_STATE_BOARDS["Alabama"]
        with tc.step(f"Select Alabama Board '{alabama['board']}' and MLS '{alabama['mls']}'"):
            roa.select_board_option(0, alabama["board"])
            roa.select_board_option(1, alabama["mls"])
            settle_boards(roa)
        tc.see(alabama["board"], alabama["mls"], alaska["board"], alaska["mls"])
        with tc.step("Click 'Next'"):
            roa.fill_and_next(lambda: select_missing_boards(roa))       # picks again what got wiped
        tc.on_page("/formal-actions", "Formal Actions page opens")
        tc.progress(45)

    if user["team"]:
        roa_formal_and_experience(page, tc, roa, shift=SHIFT)                   # TC_AO_023, TC_AO_024
        roa_sponsor_video(page, tc, roa, shift=SHIFT)                           # TC_AO_025
        roa_no_sponsor(tc, roa, shift=SHIFT)                                    # TC_AO_026, TC_AO_027
        register_standard_team(page, tc, user, roa)                             # TC_AO_028 ... TC_AO_043
        roa_continue_to_tax(tc, roa, shift=17 + (user["team"].get("role") == "admin"))  # TC_AO_044 / 045
        return
    if user["sponsor"]:
        roa_tagged_sponsor_to_success(page, tc, user, roa)           # TC_AO_023 ... TC_AO_030
        roa_continue_to_tax(tc, roa, shift=SHIFT)                    # TC_AO_031
        return

    roa_formal_to_success(page, tc, user, roa, shift=SHIFT)      # TC_AO_023 ... TC_AO_029

    with tc("TC_AO_030"):
        with tc.step("Click 'View/Edit Your Responses'"):
            roa.click(roa.button("View/Edit Your Responses"))
        tc.see("Review your Application Responses")
        answers = [PREFERRED_NAME, user["first_name"], user["last_name"], ADDRESS["line1"], ADDRESS["line2"],
                   EMERGENCY_CONTACT["name"], EMERGENCY_CONTACT["email"],
                   user["license_status"], PROFESSIONAL["nrds_id"],
                   PROFESSIONAL["brokerage"], "Not Part of a Team"]
        for lic in user["licenses"]:
            answers += [lic["state"], lic["number"]]
        for state in STATES:
            answers += [MULTI_STATE_BOARDS[state]["board"], MULTI_STATE_BOARDS[state]["mls"]]
        tc.see(*answers)

    roa_continue_to_tax(tc, roa, shift=SHIFT)                    # TC_AO_031


def roa_tagged_sponsor_to_success(page, tc, user, roa):
    """Formal actions, experience, search + tag the sponsor, not part of a team, success page."""
    sponsor = user["sponsor"]
    sponsor_texts = [sponsor["name"], sponsor["agent_id"], sponsor["state"], f"Lic # {sponsor['license']}"]
    roa_formal_and_experience(page, tc, roa, shift=SHIFT)                       # TC_AO_023, TC_AO_024
    roa_sponsor_video(page, tc, roa, shift=SHIFT,                               # TC_AO_025
                      extra_texts=[re.compile(r"Can.t Find Your Sponsor\?")])

    with tc("TC_AO_026"):
        with tc.step(f"Type '{sponsor['name']}' in 'Search by Name, License Number or ROA Agent ID'"):
            results = roa.search_sponsor(sponsor["name"])
        tc.check(results.count() >= 1, f"'{sponsor['name']}' is listed in the results", "no results")
        result = results.filter(has_text=sponsor["agent_id"]).first
        tc.see(*sponsor_texts, root=result)
        tc.see_element(result.locator("img"), "agent photo in the result")

    with tc("TC_AO_027"):
        with tc.step(f"Select '{sponsor['name']}' ({sponsor['agent_id']}) from the results"):
            roa.select_sponsor(sponsor["agent_id"])
        card = roa.selected_sponsor_card()
        tc.see(*sponsor_texts, root=card)
        tc.see_element(card.locator("img"), "sponsor photo")
        tc.see_element(card.get_by_role("button", name="Close"), "remove (X) icon")

    with tc("TC_AO_028"):
        with tc.step("Click 'Next'"):
            roa.next_with_sponsor()
        dialog = page.get_by_role("dialog")
        tc.see("Confirm & Proceed : Sponsor Selected", *sponsor_texts,
               "I acknowledge that I am choosing this agent as my sponsor", "Cancel", "Confirm", root=dialog)
        confirm = dialog.get_by_role("button", name="Confirm", exact=True)
        tc.check(confirm.is_disabled(), "'Confirm' is disabled until the box is ticked", "'Confirm' is enabled")

    with tc("TC_AO_029"):
        with tc.step("Tick 'I acknowledge that I am choosing this agent as my sponsor'"):
            roa.click(dialog.get_by_text("I acknowledge that I am choosing this agent as my sponsor"))
        tc.check(confirm.is_enabled(), "'Confirm' gets enabled after ticking", "'Confirm' is still disabled")
        with tc.step("Click 'Confirm'"):
            old_url = page.url
            roa.confirm_popup()
            roa.wait_for_url_change(old_url)
        tc.on_page("/part-of-team", "'Are you a part of a team?' page opens")
        tc.progress(60)

    with tc("TC_AO_030"):
        with tc.step("Select 'No', click 'Next'"):
            roa.answer_radio("/part-of-team", "No")
        tc.on_page("/roa-application/success", "ROA Application success page opens")
        tc.see("Congrats", user["full_name"], "Completed Your ROA Application", "View/Edit Your Responses",
               "Continue: Tax Information")
        tc.progress(70)


def settle_boards(roa, states=None, rounds=2):
    """Give the page a moment, then re-pick any Board / MLS a late page refresh wiped (max 2 rounds)."""
    for _ in range(rounds):
        roa.wait_until_ready(5_000)
        roa.page.wait_for_timeout(800)
        if not select_missing_boards(roa, states):
            return


def select_missing_boards(roa, states=None):
    """Boards page: (re)select every Board and MLS that is not shown as a chosen value (dropdowns 0..3).
    Returns True when something had to be selected again."""
    again = False
    for i, state in enumerate(STATES):
        if states and state not in states:
            continue
        for j, kind in enumerate(["board", "mls"]):
            name = MULTI_STATE_BOARDS[state][kind]
            box = roa.page.locator("input[role='combobox']").nth(2 * i + j)
            chosen = box.locator("xpath=ancestor::div[@role='group'][1]").get_by_text(name)
            if chosen.count() == 0:
                print(f"{state} {kind} '{name}' not selected any more, selecting again")
                roa.select_board_option(2 * i + j, name)
                again = True
    return again


# ============================================================
# Stage 8 - Transfer License (one card per state)
# ============================================================
def transfer_license(page, tc, user, no_newly_licensed_tag=False, tshift=0):
    """TC_AO_054 ... TC_AO_057 (tshift = how much higher this sheet numbers them)."""
    transfer = TransferLicensePage(page)

    with tc(tid(54, tshift)):
        tc.on_page("/transfer-license", "Transfer License page opens")
        tc.see("Congrats", user["full_name"], "Completed Your Application", "Transfer Your License to Realty of America",
               "Your License Transfers", "download our mobile app")
        for lic in user["licenses"]:
            state = lic["state"]
            card = transfer.license_card(state)
            if not tc.see_element(card, f"{state} license card"):
                continue
            tc.see(state, lic["number"], "Planned Transfer Date", f"{state} License Transfer Instructions",
                   "Upload Documents", root=card)
            if no_newly_licensed_tag:
                tc.check(card.get_by_text("Newly Licensed").count() == 0,
                         f"{state} card has no 'Newly Licensed' tag", "tag shown")
            planned = date_from_today(lic["transfer_days_from_today"])
            card_text = card.inner_text()
            tc.check(planned in card_text or planned.replace("/", "-") in card_text,
                     f"{state} card shows planned transfer date {planned}",
                     re.sub(r"\s+", " ", card_text)[:120])

    with tc(tid(55, tshift)):
        for state in STATES:
            button = transfer.card_action(f"{state} License Transfer Instructions", state)
            if state in DISABLED_INSTRUCTIONS_OK and not button.is_enabled():
                tc.note(f"'{state} License Transfer Instructions' button is disabled (expected, not a failure)")
                continue
            if not tc.check(button.is_enabled(), f"'{state} License Transfer Instructions' is clickable",
                            "button is disabled"):
                continue
            with tc.step(f"Click '{state} License Transfer Instructions'"):
                opened = transfer.click_and_catch(button)
            if opened.get("page"):
                opened["page"].wait_for_load_state("domcontentloaded")
                tc.check(True, f"{state} instructions open in a new tab")
                tc.note(f"{state}: {opened['page'].url[:110]}")
                opened["page"].close()
            elif opened.get("download"):
                tc.check(True, f"{state} instructions download")
            else:
                dialog = page.get_by_role("dialog")
                if tc.see_element(dialog, f"{state} instructions popup"):
                    page.keyboard.press("Escape")
                    dialog.wait_for(state="hidden", timeout=10_000)

    with tc(tid(56, tshift)):
        for state in STATES:
            card = transfer.license_card(state)
            card.scroll_into_view_if_needed()
            expired = card.get_by_text("Expired").count() > 0
            if expired:
                tc.note(f"{state} card shows 'Expired' (license expiration date is today or earlier)")
            upload = transfer.card_action("Upload Documents", state)
            if not tc.check(upload.is_enabled(), f"'Upload Documents' on the {state} card is clickable",
                            "button is disabled" + (" (card shows 'Expired')" if expired else "")):
                continue
            with tc.step(f"Click 'Upload Documents' on the {state} card and choose license_document.pdf"):
                name = transfer.upload_document(state=state)
            tc.see(name, "100% uploaded", root=transfer.license_card(state))

    with tc(tid(57, tshift)):
        check_app_store_links(tc, transfer)
