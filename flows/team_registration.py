# ============================================================
# REGISTER MY TEAM (Standard Team, as Team Leader) + TAX INFORMATION INTRO PAGE
# Used by test case 5 (flows/onboarding_register_team.py) through flows/onboarding_multi_state.py.
#   TC_AO_028 ... TC_AO_043  part of a team -> Register my Team -> Standard Team -> team form -> success page
#   TC_AO_045, TC_AO_046     'Tax Information Details' page -> Substitute W-9 form
# ============================================================
import os
import re

from pages.base_page import BasePage

TEAM_FILE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_data")
CONFIRM_TITLE = "Confirm Standard Team Registration Request"
ROLE_LABEL = {"leader": "Team Leader", "admin": "Team Admin"}
ROLE_FIELDS = {"leader": "Team Lead", "admin": "Team Admin"}       # 'Team Lead Email' / 'Team Admin Email' ...


def T(number, role=None):
    """TC id. Test case 6 (Team Admin) has one extra test case (TC_AO_039), so 039+ are one higher."""
    role = role or CURRENT["role"]
    return f"TC_AO_{number + (1 if role == 'admin' and number >= 39 else 0):03d}"


CURRENT = {"role": "leader"}


def role_field(roa, suffix):
    """Team Lead / Team Admin input (the app may name them team_lead.* or team_admin.*)."""
    return roa.page.locator(f"input[name='team_data.team_lead.{suffix}'], input[name='team_data.team_admin.{suffix}']").first


def role_radio(page, role):
    return page.locator(f"input[type='radio'][value='{role}']").first


def field(roa, name):
    """input by name (.first: Board(s) / MLS(s) have one hidden input per chosen value)."""
    return roa.page.locator(f"input[name='{name}']")


def value_of(roa, name):
    return field(roa, name).first.input_value()


def digits(text):
    return re.sub(r"\D", "", text or "")


def register_standard_team(page, tc, user, roa):
    team = user["team"]
    role = CURRENT["role"] = team.get("role", "leader")
    label, fields = ROLE_LABEL[role], ROLE_FIELDS[role]

    with tc("TC_AO_028"):
        tc.see("Are you a part of a team?", "Let us know if you are joining ROA as part of a team.", "Yes", "No",
               "Back", "Next")
        tc.progress(60)

    with tc("TC_AO_029"):
        with tc.step("Select 'Yes', click 'Next'"):
            roa.answer_radio("/part-of-team", "Yes")
        tc.on_page("/join-a-team", "'How would you like to join a team?' page opens")
        tc.see("Register my Team", "Join a Team")

    with tc("TC_AO_030"):
        tc.see("How would you like to join a team?", "Are you a Team Leader or Team Admin?",
               "Already part of a team?", "Understanding team structures can impact your business",
               "How Teams Work", "Back", "Next")
        tc.progress(65)

    with tc("TC_AO_031"):
        with tc.step("Click 'How Teams Work'"):
            opened = roa.click_and_catch(roa.button("How Teams Work"))
        new_tab = opened.get("page")
        if tc.check(new_tab is not None, "Help article opens in a new tab", "no new tab"):
            new_tab.wait_for_load_state("domcontentloaded")
            tc.note(f"How Teams Work: {new_tab.url[:120]}")
            tc.check("team" in (new_tab.url + new_tab.title()).lower(), "Article is about team structures",
                     new_tab.url[:100])
            new_tab.close()
        tc.check("/join-a-team" in page.url, "Onboarding page stays open", page.url)

    with tc("TC_AO_032"):
        with tc.step("Select 'Register my Team', click 'Next'"):
            roa.fill_and_next(lambda: roa.choose_radio("Register my Team"))
        tc.on_page("/register-types", "'Register My Team' page opens")
        tc.see("Standard Team", "Marketing Collective", "Domestic Team")

    with tc("TC_AO_033"):
        tc.see("Register My Team", "Let us know if you are joining ROA as part of a team.", "Back", "Next")
        tc.progress(65)

    with tc("TC_AO_034"):
        tc.see("$10 million in closed volume OR 30 closed units", "$14,000 Company Dollar Cap",
               "$7,000 with a Minimum Split of 15%", "share a marketing name", "no formal team agreement, no team lead",
               "no required splits", "legally married", "file taxes jointly", "share one cap",
               "only one 1099")

    with tc("TC_AO_035"):
        with tc.step("Select 'Standard Team', click 'Next'"):
            roa.fill_and_next(lambda: roa.choose_radio("Standard Team"))
        tc.on_page("/about-your-team", "'Tell Us About Your Team' page opens")

    with tc("TC_AO_036"):
        with tc.step("Wait for the team form to load"):
            page.wait_for_function("() => document.querySelectorAll('form input').length > 5", timeout=30_000)
            roa.wait_until_ready(10_000)
        tc.see("Tell Us About Your Team", "Team Name", "Team Volume Last 12 Months", "Team Transactions Last 12 Months",
               "Team Contact Email", "Team Phone Number", "Primary State", "City", "Real Estate Board(s)",
               "MLS Membership(s)", "Team Website", "Are you a Team Leader or Team Admin?", "Team Leader", "Team Admin",
               "First Name", "Last Name", "Team Lead Email", "Team Lead Phone Number", "Team Lead License #",
               "Team Lead Primary State", "Upload Documents", "addendum to the Independent Contractor Agreement")
        tc.progress(65)

    with tc("TC_AO_037"):
        primary = user["licenses"][0]
        same = [("team_data.email", user["email"], "Team Contact Email"),
                ("team_data.team_lead.first_name", user["first_name"], "Team Lead First Name"),
                ("team_data.team_lead.last_name", user["last_name"], "Team Lead Last Name"),
                ("team_data.team_lead.email", user["email"], "Team Lead Email"),
                ("team_data.team_lead.primary_license_no", primary["number"], "Team Lead License #")]
        for name, expected, label in same:
            value = value_of(roa, name)
            tc.check(value == expected, f"{label} prefilled '{expected}'", f"shows '{value}'")
        for name, label in [("team_data.phone_number", "Team Phone Number"),
                            ("team_data.team_lead.phone_number", "Team Lead Phone Number")]:
            value = value_of(roa, name)
            tc.check(digits(value).endswith(user["phone_number"]), f"{label} prefilled", f"shows '{value}'")
        for name, label in [("team_data.state", "Primary State"), ("team_data.board", "Real Estate Board(s)"),
                            ("team_data.mls", "MLS Membership(s)"), ("team_data.closed_volumes", "Team Volume"),
                            ("team_data.team_lead.primary_state", "Team Lead Primary State")]:
            # Board(s) / MLS(s) can hold several values (one hidden input each)
            values = [v for v in field(roa, name).evaluate_all("els => els.map(e => e.value)") if v]
            tc.check(bool(values), f"{label} prefilled", "empty")
        leader = page.locator("input[type='radio'][value='leader']")
        tc.check(leader.count() and leader.first.is_checked(), "'Team Leader' selected by default", "not selected")

    with tc("TC_AO_038"):
        tc.see("pdf, doc, docx, XLSX, XLS or zip (max. 5mb)")
        with tc.step(f"Upload {team['file']}"):
            field(roa, "team_data.documents").set_input_files(os.path.join(TEAM_FILE_DIR, team["file"]))
        tc.see(team["file"], "100% uploaded")
        # file card = file icon + name/'100% uploaded' + a pink remove (X) icon
        card = page.locator("div").filter(has_text=team["file"]).filter(has=page.locator("svg[color='#DB1264']")).last
        tc.see_element(card.locator("svg[color='#DB1264']"), "remove (X) icon on the file")

    if role == "admin":
        with tc("TC_AO_039"):
            with tc.step("Select 'Team Admin' under 'Are you a Team Leader or Team Admin?'"):
                roa.choose_radio("Team Admin")
                page.wait_for_timeout(500)
            tc.check(role_radio(page, "admin").is_checked(), "'Team Admin' selected", "not selected")
            tc.check(not role_radio(page, "leader").is_checked(), "'Team Leader' unselected", "still selected")
            tc.see("First Name", "Last Name", "Team Admin Email", "Team Admin Phone Number", "Team Admin License #",
                   "Team Admin Primary State")
            check_role_prefilled(tc, roa, user, fields)

    with tc(T(39)):
        with tc.step(f"Enter Team Name '{team['name']}', City '{team['city']}', MLS '{team['mls']}', website, "
                     f"role '{label}', click 'Next'"):
            fill_team_form(roa, user)
            roa.click(roa.next_button())
            roa.wait_visible(page.get_by_role("dialog").get_by_text(CONFIRM_TITLE))
        tc.check(role_radio(page, role).is_checked(), f"'{label}' selected", "not selected")
        tc.see(CONFIRM_TITLE)

    dialog = page.get_by_role("dialog")
    with tc(T(40)):
        tc.see(CONFIRM_TITLE, "You have entered the details to", "Register your own team",
               "a team registration request will be submitted to the admin for approval",
               "you will not be able to edit the information", "Are you sure you want to proceed?", "Close",
               "Confirm", root=dialog)
        tc.see_element(dialog.locator("img[alt='closeIcon']"), "X icon")

    with tc(T(41)):
        with tc.step("Click 'Close'"):
            roa.click(dialog.get_by_role("button", name="Close", exact=True))
            dialog.wait_for(state="hidden")
        tc.check("/about-your-team" in page.url, "Still on 'Tell Us About Your Team'", page.url)
        with tc.step("Click 'Next' again, then the X icon"):
            roa.click(roa.next_button())
            roa.wait_visible(dialog.get_by_text(CONFIRM_TITLE))
            roa.click(dialog.locator("img[alt='closeIcon']"))
            dialog.wait_for(state="hidden")
        kept = value_of(roa, "team_data.identity")
        tc.check(kept == team["name"], "Entered details are kept", f"Team Name shows '{kept}'")
        tc.see(team["file"])
        tc.check(field(roa, "team_data.identity").is_editable(), "Details can still be edited", "not editable")

    with tc(T(42)):
        with tc.step("Click 'Next', then 'Confirm'"):
            roa.click(roa.next_button())
            roa.wait_visible(dialog.get_by_text(CONFIRM_TITLE))
            old_url = page.url
            roa.click(dialog.get_by_role("button", name="Confirm", exact=True))
            roa.wait_for_url_change(old_url)
        tc.on_page("/roa-application/success", "ROA Application success page opens")
        tc.progress(70)

    with tc(T(43)):
        tc.see("Congrats", user["full_name"], "Completed Your ROA Application", "making great progress",
               "provide your tax information", "Feel free to go back and view or edit any of your responses",
               "View/Edit Your Responses", "Continue: Tax Information")
        tc.progress(70)


def fill_team_form(roa, user):
    """Fill what is not prefilled: Team Name, City, extra MLS, website, Team Lead License # (if empty)."""
    team = user["team"]
    roa.fill(field(roa, "team_data.identity"), team["name"])
    if value_of(roa, "team_data.city") == "":
        roa.select_dropdown_by_typing("City", team["city"])
    roa.select_dropdown_containing("MLS Membership(s)", team["mls"])
    roa.fill(field(roa, "team_data.website"), team["website"])
    license_box = role_field(roa, "primary_license_no")
    if license_box.input_value() == "":
        roa.fill(license_box, user["licenses"][0]["number"])
    role = team.get("role", "leader")
    if not role_radio(roa.page, role).is_checked():
        roa.choose_radio(ROLE_LABEL[role])


def check_role_prefilled(tc, roa, user, fields):
    """Team Lead / Team Admin section shows the agent's own details."""
    for suffix, expected, name in [("first_name", user["first_name"], "First Name"),
                                   ("last_name", user["last_name"], "Last Name"),
                                   ("email", user["email"], f"{fields} Email"),
                                   ("primary_license_no", user["licenses"][0]["number"], f"{fields} License #")]:
        value = role_field(roa, suffix).input_value()
        tc.check(value == expected, f"{name} prefilled '{expected}'", f"shows '{value}'")
    phone = role_field(roa, "phone_number").input_value()
    tc.check(digits(phone).endswith(user["phone_number"]), f"{fields} Phone Number prefilled", f"shows '{phone}'")
    state = role_field(roa, "primary_state").input_value()
    tc.check(state != "", f"{fields} Primary State prefilled", "empty")


def tax_intro(page, tc):
    """'Tax Information Details' page (step 1) -> Next -> Substitute W-9 form (step 2)."""
    tax = BasePage(page)
    with tc(T(45)):
        tc.on_page("/tax-information/step-1", "'Tax Information Details' page opens")
        tc.see("Tax Information Details", "To comply with IRS regulations", "Why do we need this?", "$600",
               "prevents delays in receiving future payments", "This form is designed with your security in mind", "encrypted", "Next")
        tc.progress(70)

    with tc(T(46)):
        with tc.step("Click 'Next'"):
            tax.click_next()
        tc.on_page("/tax-information/step-2", "'Substitute W-9 Form' page opens")
