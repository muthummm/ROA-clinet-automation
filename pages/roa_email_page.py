from config import SLOW_TIMEOUT
from pages.base_page import BasePage


class RoaEmailPage(BasePage):

    def complete(self, user):
        self.wait_for_email_page()
        self.choose_suggested_email()
        self.send_code(user["email"])
        self.verify_code()
        self.submit()
        self.continue_to_transfer_license()

    def wait_for_email_page(self):
        self.wait_for_page("/setup-roa-email/step-1", timeout=SLOW_TIMEOUT)

    def send_code(self, forwarding_email):
        self.fill(self.input("forwarding_email"), forwarding_email)
        self.click(self.button("Send code"))
        self.wait_visible(self.page.locator("input[aria-label='Please enter your pin code']").first)

    def verify_code(self):
        self.enter_otp()
        self.wait_visible(self.page.get_by_text("Forwarding email verified successfully"))

    def submit(self):
        """Tick the acknowledgement, Next + confirm popup (the email dropdown sometimes resets -> pick again)."""
        if not self.page.locator("input[type='checkbox']").last.is_checked():
            self.click(self.page.get_by_text("I acknowledge that my Realty of America email", exact=False))
        old_url = self.page.url
        for attempt in range(1, 4):
            self.click(self.next_button())
            try:
                self.confirm_popup(timeout=8_000)
                break
            except Exception:
                print(f"ROA email not accepted (attempt {attempt}), selecting again")
                self.choose_suggested_email()
                self.page.wait_for_timeout(1000)
        else:
            raise AssertionError("Could not submit ROA email")
        self.wait_for_url_change(old_url)
        self.wait_for_page("/setup-roa-email/step-2")

    def continue_to_transfer_license(self):
        self.click(self.button("Continue: Transfer License"))
        self.confirm_popup_if_present()
        self.wait_for_page("/transfer-license")

    def choose_suggested_email(self):
        available = self.page.get_by_text("This email address is available!")
        for attempt in range(1, 4):
            try:
                self.select_first_option("Suggested ROA Email Address", close_after=False)
                self.wait_visible(available)
                break
            except Exception:
                if available.is_visible():
                    break
                if attempt == 3:
                    raise
                # the suggestions reload while the page is still loading and close the list -> open it again
                print(f"Suggested ROA email not picked (attempt {attempt}), opening the list again")
                self.page.keyboard.press("Escape")
                self.wait_until_ready(5000)
