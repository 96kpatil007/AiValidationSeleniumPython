import os
import time
import pickle
import re
import hashlib
from selenium.webdriver.common.by import By
import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    ElementClickInterceptedException,
    ElementNotInteractableException,
    TimeoutException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager

from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver import ActionChains


class EAppsTester:
    def robust_click(self, driver, elem, timeout=5):
        """
        Scrolls element into view, waits for it to be clickable, and clicks it. Robust for special-case buttons.
        """
        try:
            WebDriverWait(driver, timeout).until(
                lambda d: elem.is_displayed() and elem.is_enabled()
            )
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", elem
            )
            try:
                elem.click()
            except Exception as click_err:
                print(
                    f"[robust_click] Native click failed: {click_err}, trying JS click..."
                )
                driver.execute_script("arguments[0].click();", elem)
            print("[robust_click] Clicked on the element")
            return True
        except Exception as e:
            print(f"[robust_click] Failed to click element: {e}")
            return False

    @staticmethod
    def with_retry(max_attempts=3, delay=1):
        """Decorator factory to retry function on StaleElementReferenceException"""

        def decorator(func):
            def wrapper(self, *args, **kwargs):
                attempts = 0
                while attempts < max_attempts:
                    try:
                        return func(self, *args, **kwargs)
                    except StaleElementReferenceException:
                        attempts += 1
                        if attempts == max_attempts:
                            raise
                        time.sleep(delay)
                        continue

            return wrapper

        return decorator

    def js_set_input_value(self, driver, element, value):
        driver.execute_script(
            """
            var elem = arguments[0];
            var val = arguments[1];
            elem.focus();
            elem.value = val;
            elem.dispatchEvent(new Event('input', { bubbles: true }));
            elem.dispatchEvent(new Event('change', { bubbles: true }));
        """,
            element,
            value,
        )

    @with_retry(max_attempts=3, delay=1)
    def handle_after_dropdown_clicks(self, driver):
        try:
            # Wait a bit to let page update after dropdown
            print("⏳ Waiting for page update after dropdown...")
            time.sleep(2)  # you can tune this

            print("🔎 Waiting for 'Find Available Products' button...")
            find_products_btn = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.ID, "btnFindAvailableProducts"))
            )
            print("✅ Clicking 'Find Available Products'")
            self.robust_click(driver, find_products_btn)

            # Wait longer for IGO button to appear
            print("🔎 Waiting for 'IGO' button...")
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.ID, "GridView1_ctl02_btnIgo1"))
            )
            igo_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "GridView1_ctl02_btnIgo1"))
            )
            print("✅ Clicking 'IGO' button")
            self.robust_click(driver, igo_btn)

        except Exception as e:
            print(f"❌ Error during post-dropdown button clicks: {e}")

    def handle_email_input(self, driver, elem, email="chet@watealife.com"):
        try:
            tag = elem.tag_name.lower()
            typ = elem.get_attribute("type") or ""
            pattern = elem.get_attribute("pattern") or ""
            maxl = elem.get_attribute("maxlength") or ""
            nam = elem.get_attribute("name") or ""
            clas = elem.get_attribute("class") or ""
            Val = elem.get_attribute("value") or ""
            KollabId = elem.get_attribute("kollabuniqueid") or ""
            alt_id = elem.get_attribute("alt_id") or elem.get_attribute("id") or ""
        except Exception as e:
            print(f"⚠️ Error getting element attributes: {e}")
            # fallback default values if needed, or raise again
            tag = typ = pattern = maxl = nam = clas = Val = KollabId = alt_id = ""

        placeholder_like_values = ["MM", "DD", "YYYY", "YY"]

        if Val.strip() and Val.strip().upper() not in placeholder_like_values:
            print(f"⏭️ Skipped already filled email input: {alt_id} - '{Val}'")
            return True

        if elem.is_displayed() and elem.is_enabled():
            elem.clear()
            elem.send_keys(email)
            print(f"📧 Filled email: {alt_id}")
        else:
            print("⚠️ Email input not interactable")

    def handle_phone_input(self, driver, elem, phone_number="(123) 456-7890"):
        try:
            tag = elem.tag_name.lower()
            typ = elem.get_attribute("type") or ""
            pattern = elem.get_attribute("pattern") or ""
            maxl = elem.get_attribute("maxlength") or ""
            nam = elem.get_attribute("name") or ""
            clas = elem.get_attribute("class") or ""
            Val = elem.get_attribute("value") or ""
            KollabId = elem.get_attribute("kollabuniqueid") or ""
            alt_id = elem.get_attribute("alt_id") or elem.get_attribute("id") or ""
        except Exception as e:
            print(f"⚠️ Error getting element attributes: {e}")
            tag = typ = pattern = maxl = nam = clas = Val = KollabId = alt_id = ""

        placeholder_like_values = ["MM", "DD", "YYYY", "YY"]

        if Val.strip() and Val.strip().upper() not in placeholder_like_values:
            print(f"⏭️ Skipped already filled phone input: {alt_id} - '{Val}'")
            return True

        if elem.is_displayed() and elem.is_enabled():
            elem.clear()
            elem.send_keys(phone_number)
            print(f"📞 Filled phone number: {alt_id}")
        else:
            print("⚠️ Phone input not interactable")

    @with_retry(max_attempts=3, delay=1)
    def handle_text_input(self, driver, elem):
        """Handle generic text/email/password AND special date inputs"""
        try:
            tag = elem.tag_name.lower()
            typ = elem.get_attribute("type") or ""
            pattern = elem.get_attribute("pattern") or ""
            maxl = elem.get_attribute("maxlength") or ""
            nam = elem.get_attribute("name") or ""
            clas = elem.get_attribute("class") or ""
            Val = elem.get_attribute("value") or ""
            KollabId = elem.get_attribute("kollabuniqueid") or ""
            alt_i1d = alt_id = (
                elem.get_attribute("alt_id") or elem.get_attribute("id") or ""
            )

            # 👉 SKIP if already filled
            existing_value = elem.get_attribute("value") or ""
            # List of values that should NOT trigger a skip
            placeholder_like_values = ["MM", "DD", "YYYY", "YY"]

            # Only skip if value is *not* in placeholder list and has actual content
            if (
                existing_value.strip()
                and existing_value.strip().upper() not in placeholder_like_values
            ):
                print(f"⏭️ Skipped already filled input: {alt_id} - '{existing_value}'")
                return True

            # If this is a text input with pattern="[0-9]*", it's one of the date fields
            if tag == "input" and typ == "text" and pattern == "[0-9]*":
                label = elem.get_attribute("aria-label") or ""
                if Val == "MM":
                    self.js_set_input_value(driver, elem, "07")
                elif Val == "DD":
                    self.js_set_input_value(driver, elem, "25")
                elif Val == "YYYY":
                    self.js_set_input_value(driver, elem, "2001")

                else:
                    # Pattern matched but label didn't match – default numeric
                    elem.send_keys("20")
                    print("📝 Filled unknown numeric:", "0")

            # Otherwise, normal generic text field

            # For Email
            elif tag == "input" and typ == "email":
                elem.send_keys("chet@watealife.com")
                print(f"📧 Filled email: {alt_id}")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

                print(
                    f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )

            # Zip code (note the ID fix below)
            elif tag == "input" and nam == "zip_code":
                elem.send_keys("10001")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

                print(f"📮 Filled ZIP: {alt_id}")

            # Base Amount
            # elif tag == "input" and typ == "text" and alt_i1d in ("POL_BaseAmt"):
            #     elem.send_keys("2026")
            #     print(f"🏠 Filled Apt: {alt_id}")

            # # Month
            # elif tag == "input" and typ == "text" and alt_i1d in ("PIMonEmployed"):
            #     elem.send_keys("2026")
            #     print(f"🏠 Filled Apt: {alt_id}")

            # # years
            # elif tag == "input" and typ == "text" and alt_i1d in ("PIYrsEmployed"):
            #     elem.send_keys("2026")
            #     print(f"🏠 Filled Apt: {alt_id}")

            # birthdate
            elif tag == "input" and nam == "date_of_birth":
                elem.send_keys("02022001")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

                print(f"📮 Filled Birth date: {alt_id}")

            # spousebirthdate
            elif tag == "input" and nam == "spouse_date_of_birth":
                elem.send_keys("02022002")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

                print(f"📮 Filled Birth date: {alt_id}")

            # child 2 & 4 birthdate
            elif tag == "input" and nam in (
                "child_2_date_of_birth,child_4_date_of_birth"
            ):
                elem.send_keys("02022010")
                print(f"📮 Filled Birth date: {alt_id}")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

            # child 1 & 3 birthdate
            elif tag == "input" and nam in (
                "child_1_date_of_birth,child_3_date_of_birth"
            ):
                elem.send_keys("02022016")
                time.sleep(0.5)  # Give DOM time to update
                actual_value = elem.get_attribute("value")
                print(f"📋 Post-interaction value for {Id}: '{actual_value}'")

                print(f"📮 Filled Birth date: {alt_id}")
            # Apt section
            # elif tag == "input" and typ == "text" and "apt" in alt_i1d.lower():
            #     elem.send_keys("3")
            #     print(f"🏠 Filled Apt: {alt_id}")
            elif tag == "input" and nam == "phone_number":
                elem.send_keys("9879789778")
                print(
                    f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
            # elif (
            #     tag == "input"
            #     and typ == "text"
            #     and alt_i1d
            #     in ("PIPHONE_Home", "PIPHONE_Business", "PIPHONE_Alt", "PISSN")
            # ):
            #     elem.send_keys("9475823595")
            #     print(
            #         f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
            #     )

            elif tag == "input" and nam in ("first_name,last_name"):
                elem.send_keys("test")
                print(f"📧 Filled email: {alt_id}")

                print(
                    f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
            # # Address line
            # elif tag == "input" and typ == "text" and alt_i1d in ("PIAddressLine1"):
            #     elem.send_keys("6305 Balboa LnApollo Beach, Florida(FL)")
            #     print(
            #         f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
            #     )

            # # City
            # elif tag == "input" and typ == "text" and alt_i1d in ("PICity"):
            #     elem.send_keys("6305 Balboa LnApollo Beach, Florida(FL)")
            #     print(
            #         f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
            #     )

            # elif tag == "input" and typ == "number":
            #     elem.send_keys("24")
            #     print(f"📧 Filled email: {alt_id}")

            #     print(
            #         f"📝 Filled text input: {elem.get_attribute('name') or elem.get_attribute('id')}"
            #     )
            else:
                # Other types (password/email etc)
                elem.send_keys("testing")
                print(
                    f"📝 Filled other type input ({typ}): {elem.get_attribute('name') or elem.get_attribute('id')}"
                )

            return True
        except Exception as e:
            print(f"⚠️ Text input error: {e}")
            return False

    @with_retry(max_attempts=3, delay=1)
    def handle_radio_button(self, driver, elem):
        """Handle radio button inputs: select if not already selected."""
        try:
            if not elem.is_selected():
                print(
                    f"🔘 Selecting radio button: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
                return self.safe_click(driver, elem)
            else:
                print(
                    f"🔘 Radio button already selected: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
                return True
        except Exception as e:
            print(f"⚠️ Radio button error: {e}")
            return False

    @with_retry(max_attempts=3, delay=1)
    def select_dropdown_option(
        self, driver, dropdown_xpath, option_text=None, option_index=None
    ):
        """Generic function to select dropdown options"""
        try:
            # Open dropdown
            dropdown = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, dropdown_xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView();", dropdown)
            dropdown.click()

            # Find dropdown menu

            menu_locators = [
                f"{dropdown_xpath}/following-sibling::div[contains(@class, 'dropdown-menu')]",
                f"{dropdown_xpath}/following-sibling::ul",
                f"{dropdown_xpath}/../div[contains(@class, 'dropdown-menu')]",
            ]

            menu = None
            for locator in menu_locators:
                try:
                    menu = WebDriverWait(driver, 5).until(
                        EC.visibility_of_element_located((By.XPATH, locator))
                    )
                    break
                except:
                    continue

            if not menu:
                raise RuntimeError(f"Dropdown menu not found for: {dropdown_xpath}")

            # Select option
            if option_text:
                normalized_text = " ".join(option_text.strip().split())
                option = menu.find_element(
                    By.XPATH,
                    f".//*[li/a | li | a][normalize-space()='{normalized_text}']",
                )
            elif option_index is not None:
                option = menu.find_element(
                    By.XPATH, f"(.//li/a | .//li | .//a)[{option_index}]"
                )
            else:
                raise ValueError("Must specify option_text or option_index")

            driver.execute_script("arguments[0].scrollIntoView();", option)
            option.click()
            return True

        except Exception as e:
            print(f"Dropdown selection error: {e}")
            return False

    @with_retry(max_attempts=3, delay=1)
    def handle_dropdown(self, driver, elem):
        """Handle both standard <select> dropdowns and custom dropdown components"""
        try:
            tag = elem.tag_name.lower()

            # First try standard HTML select dropdown
            if tag == "select":
                try:
                    # Ensure element is visible and enabled
                    if not elem.is_displayed() or not elem.is_enabled():
                        print("⚠️ Select element not visible/enabled, trying JavaScript")
                        driver.execute_script(
                            "arguments[0].style.display='block';", elem
                        )
                        driver.execute_script(
                            "arguments[0].removeAttribute('disabled');", elem
                        )

                    select = Select(elem)
                    if len(select.options) > 2:
                        # Try selecting by visible text first
                        try:
                            select.select_by_visible_text(select.options[1].text)
                            print(
                                f"🔽 Selected option 2 ('{select.options[1].text}') from standard <select> dropdown"
                            )
                            return True

                        except:
                            # Fall back to index if text selection fails
                            select.select_by_index(3)
                            print(
                                f"🔽 Selected option 2 (by index) from standard <select> dropdown"
                            )
                            return True
                    elif len(select.options) > 0:
                        select.select_by_index(4)
                        print(
                            f"🔽 Selected first option (only option) from standard <select> dropdown"
                        )
                        return True
                    else:
                        print("⚠️ No options found in standard <select> dropdown")
                        return False
                except Exception as e:
                    print(
                        f"⚠️ Standard select failed, trying custom dropdown handling: {e}"
                    )
                    # Fall through to custom dropdown handling

            # For custom dropdowns (including Bootstrap selectpicker)
            elem_xpath = self._get_xpath_for_element(driver, elem)
            if not elem_xpath:
                print("⚠️ Could not generate XPath for dropdown element")
                return False

            # Special handling for Bootstrap selectpicker
            if "selectpicker" in (elem.get_attribute("class") or ""):
                print("🔽 Handling Bootstrap selectpicker dropdown")
                # Click the visible toggle button instead of the hidden select
                toggle_xpath = f"{elem_xpath}/following-sibling::div[contains(@class, 'dropdown-toggle')]"
                return self.select_dropdown_option(driver, toggle_xpath, option_index=2)
            else:
                return self.select_dropdown_option(driver, elem_xpath, option_index=2)

        except Exception as e:
            print(f"⚠️ Dropdown handling error: {e}")
            return False

    def _get_xpath_for_element(self, driver, element):
        """Generate XPath for an element"""
        script = """
        function getElementXPath(element) {
            if (element.id !== '')
                return '//*[@id=\"' + element.id + '\"]';
            if (element === document.body)
                return '/html/body';

            var ix = 0;
            var siblings = element.parentNode.childNodes;
            for (var i = 0; i < siblings.length; i++) {
                var sibling = siblings[i];
                if (sibling === element)
                    return getElementXPath(element.parentNode) + '/' + element.tagName.toLowerCase() + '[' + (ix + 1) + ']';
                if (sibling.nodeType === 1 && sibling.tagName === element.tagName)
                    ix++;
            }
        }
        return getElementXPath(arguments[0]);
        """
        try:
            return driver.execute_script(script, element)
        except:
            return None

    def month_input_value(self, driver, elem):
        try:
            elem.clear()
            elem.send_keys("02")
            print(
                f"📝 Filled text input: {elem.get_attribute('class') or elem.get_attribute('pattern=[0-9]*')}"
            )
            return True
        except Exception as e:
            print(f"⚠️ Text input error: {e}")
            return False

    def click_submit_button(self, driver, timeout=5, max_clicks=5):
        """Click the first visible and enabled submit button, then handle dynamic buttons with robust checks and scrolling."""
        wait = WebDriverWait(driver, timeout)
        # Step 1: Click the first generic submit button
        try:
            submit_btn = wait.until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "input[type='submit'],button[type='submit']")
                )
            )
            btn_id = submit_btn.get_attribute("id")
            btn_name = submit_btn.get_attribute("name")
            print(f"[DEBUG] Found submit button: name={btn_name}, id={btn_id}")
            # Scroll into view and robust checks before clicking
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", submit_btn
            )
            if not submit_btn.is_displayed():
                print("[ERROR] Submit button is not displayed after scroll.")
                return
            if not submit_btn.is_enabled():
                print("[ERROR] Submit button is not enabled after scroll.")
                return
            self.safe_click(driver, submit_btn)
            # Wait for the button to become stale, invisible, or disabled
            try:
                wait.until(
                    lambda d: not submit_btn.is_displayed()
                    or not submit_btn.is_enabled()
                )
            except Exception:
                pass
            time.sleep(0.5)
        except Exception as e:
            print(f"[ERROR] Could not find/click first submit button: {e}")
            return

        # Step 2: Find and click the specific button with id 'GridView1_ctl26_btnIgo1' (updated XPath)
        try:
            igo_btns = driver.find_elements(
                By.XPATH, "//*[@id='GridView1_ctl26_btnIgo1']"
            )
            print(f"[DEBUG] Found {len(igo_btns)} GridView1_ctl26_btnIgo1 buttons.")
            for btn in igo_btns:
                try:
                    # Scroll into view and robust checks before clicking
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", btn
                    )
                    if not btn.is_displayed():
                        print(
                            f"[INFO] GridView1_ctl26_btnIgo1 button is not displayed after scroll."
                        )
                        continue
                    if not btn.is_enabled():
                        print(
                            f"[INFO] GridView1_ctl26_btnIgo1 button is not enabled after scroll."
                        )
                        continue
                    wait.until(EC.element_to_be_clickable(btn))
                    print(
                        f"[DEBUG] Clicking GridView1_ctl26_btnIgo1 button: id={btn.get_attribute('id')}"
                    )
                    self.safe_click(driver, btn)
                    # Wait for the button to become stale, invisible, or disabled
                    try:
                        wait.until(
                            lambda d: not btn.is_displayed() or not btn.is_enabled()
                        )
                    except Exception:
                        pass
                    time.sleep(0.5)
                except Exception as e:
                    print(f"[INFO] GridView1_ctl26_btnIgo1 button not clickable: {e}")
        except Exception as e:
            print(f"[INFO] No GridView1_ctl26_btnIgo1 buttons found: {e}")

    def click_radio_by_value(self, driver, name, value, timeout=10):
        locator = (By.XPATH, f"//input[@name='{name}' and @value='{value}']")
        element = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )
        try:
            element.click()
        except Exception:
            driver.execute_script("arguments[0].click();", element)


    @with_retry(max_attempts=3, delay=1)
    def click_action_button(self, driver, timeout=5, max_clicks=5):
        """Click the first visible and enabled submit button, then handle dynamic buttons with robust checks and scrolling."""
        wait = WebDriverWait(driver, timeout)
        # Step 1: Click the first generic submit button
        try:
            submit_btn = wait.until(
                # Update selector to include type='button'
                EC.element_to_be_clickable(
                    (
                        By.CSS_SELECTOR,
                        "input[type='submit'], button[type='submit'], input[type='button'], button[type='button']",
                    )
                )
            )

            btn_id = submit_btn.get_attribute("id")
            btn_name = submit_btn.get_attribute("name")
            print(f"[DEBUG] Found submit button: name={btn_name}, id={btn_id}")
            # Scroll into view and robust checks before clicking
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", submit_btn
            )
            if not submit_btn.is_displayed():
                print("[ERROR] Submit button is not displayed after scroll.")
                return
            if not submit_btn.is_enabled():
                print("[ERROR] Submit button is not enabled after scroll.")
                return
            self.safe_click(driver, submit_btn)
            # Wait for the button to become stale, invisible, or disabled
            try:
                wait.until(
                    lambda d: not submit_btn.is_displayed()
                    or not submit_btn.is_enabled()
                )
            except Exception:
                pass
            time.sleep(0.5)
        except Exception as e:
            print(f"[ERROR] Could not find/click first submit button: {e}")
            return

        # Step 2: Find and click the specific button with id 'GridView1_ctl26_btnIgo1' (updated XPath)
        try:
            igo_btns = driver.find_elements(
                By.XPATH, "//*[@id='GridView1_ctl26_btnIgo1']"
            )
            print(f"[DEBUG] Found {len(igo_btns)} GridView1_ctl26_btnIgo1 buttons.")
            for btn in igo_btns:
                try:
                    # Scroll into view and robust checks before clicking
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", btn
                    )
                    if not btn.is_displayed():
                        print(
                            f"[INFO] GridView1_ctl26_btnIgo1 button is not displayed after scroll."
                        )
                        continue
                    if not btn.is_enabled():
                        print(
                            f"[INFO] GridView1_ctl26_btnIgo1 button is not enabled after scroll."
                        )
                        continue
                    wait.until(EC.element_to_be_clickable(btn))
                    print(
                        f"[DEBUG] Clicking GridView1_ctl26_btnIgo1 button: id={btn.get_attribute('id')}"
                    )
                    self.safe_click(driver, btn)
                    # Wait for the button to become stale, invisible, or disabled
                    try:
                        wait.until(
                            lambda d: not btn.is_displayed() or not btn.is_enabled()
                        )
                    except Exception:
                        pass
                    time.sleep(0.5)
                except Exception as e:
                    print(f"[INFO] GridView1_ctl26_btnIgo1 button not clickable: {e}")
        except Exception as e:
            print(f"[INFO] No GridView1_ctl26_btnIgo1 buttons found: {e}")

    @with_retry(max_attempts=3, delay=1)
    def handle_checkbox(self, driver, elem):
        """Handle checkbox inputs"""
        try:
            if not elem.is_selected():
                print(
                    f"☑ Clicking checkbox: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
                return self.safe_click(driver, elem)
            else:
                print(
                    f"☑ Checkbox already checked: {elem.get_attribute('name') or elem.get_attribute('id')}"
                )
                return True
        except Exception as e:
            print(f"⚠️ Checkbox error: {e}")
            return False

    @with_retry(max_attempts=3, delay=1)
    def _set_date_via_javascript(self, driver, elem):
        """Set date using JavaScript"""
        driver.execute_script("arguments[0].value = '02/02/2002';", elem)
        print("Set date via JavaScript")
        return True

    @with_retry
    def handle_button(self, driver, elem):
        """Handle button elements"""
        try:
            print(
                f"🖱️ Clicking button: {elem.text or elem.get_attribute('value') or elem.get_attribute('name')}"
            )
            return self.safe_click(driver, elem)
        except Exception as e:
            print(f"⚠️ Button error: {e}")
            return False

    # @with_retry
    # def handle_textarea(self, driver, elem):
    #     """Handle textarea elements"""
    #     try:
    #         elem.clear()
    #         elem.send_keys("This is a test textarea content.")
    #         print(f"📝 Filled textarea: {elem.get_attribute('name') or elem.get_attribute('id')}")
    #         return True
    #     except Exception as e:
    #         print(f"⚠️ Textarea error: {e}")
    #         return False
    def handle_all_radio_buttons(self, driver):

        # Get all radio inputs
        radio_inputs = driver.find_elements("xpath", "//input[@type='radio']")

        for radio in radio_inputs:
            try:
                # Click the radio button directly if possible
                if radio.is_displayed() and radio.is_enabled():
                    radio.click()
                else:
                    raise Exception("Radio not clickable")
            except:
                # If clicking radio input fails, click its label
                radio_id = radio.get_attribute("id")
                if radio_id:
                    try:
                        label = driver.find_element(
                            "xpath", f"//label[@for='{radio_id}']"
                        )
                        if label.is_displayed() and label.is_enabled():
                            label.click()
                    except:
                        pass  # Ignore if no label found

    def wait_for_element_and_click(self, xpath: str, timeout: int = 30):
        """
        Waits for an element in the current window and clicks it when available.
        """
        print(f"⏳ Waiting for element by XPath: {xpath}")
        driver = webdriver.Chrome()

        try:
            element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )

            driver.execute_script("arguments[0].scrollIntoView(true);", element)
            time.sleep(0.5)

            try:
                element.click()
            except Exception as click_err:
                print(f"⚠️ Native click failed: {click_err}, trying JS click...")
                driver.execute_script("arguments[0].click();", element)

            print("🖱️ Clicked on the element")

        except Exception as e:
            print(f"❌ Failed to find/click element: {e}")
            try:
                current_url = driver.current_url
                print(f"🌐 Current URL: {current_url}")
            except Exception as url_err:
                print(f"⚠️ Could not get current URL: {url_err}")

        print("✅ Access Given to the client")

    def safe_click(self, driver, elem):

        try:
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", elem
            )
            if elem.is_displayed() and elem.is_enabled():
                elem.click()
            else:
                print("[ERROR] Element not clickable: not displayed or not enabled")
        except Exception as e:
            print(f"[ERROR] safe_click failed: {e}")

    def generate_html_report(self, element_report, filename="ui_element_report.html"):
        html_content = """
        <html>
        <head>
            <title>UI Element Interaction Report</title>
            <style>
                body { font-family: Arial, sans-serif; padding: 20px; }
                table { border-collapse: collapse; width: 100%; }
                th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                .success { background-color: #e6ffe6; }       /* Green for reflected success */
                .fail { background-color: #ffe6e6; }          /* Red for interaction failure */
                .mismatch { background-color: #fff5cc; }      /* Orange for mismatches */
                .missing-agent { background-color: #fff0b3; } /* Yellow for not found on agent */
                .neutral { background-color: #f9f9f9; }       /* Gray for fallback */
            </style>
        </head>
        <body>
            <h2>UI Element Interaction Report</h2>
            <table>
                <tr>
                    <th>#</th>
                    <th>By Agent Side</th>
                    <th>By Client Side</th>
                    <th>Tag</th>
                    <th>Type</th>
                    <th>Name</th>
                    <th>ID</th>
                    <th>Alt ID</th>
                    <th>Class</th>
                    <th>Value</th>
                    <th>kollabuniqueid</th>
                    <th>Status</th>
                    <th>Reason</th>
                   
                </tr>
        """

        for idx, elem in enumerate(element_report, start=1):
            # Determine CSS row class
            if elem["status"] != "interacted":
                status_class = "fail"
            elif "Mismatch" in elem["agent_side"]:
                status_class = "mismatch"
            elif elem["agent_side"] == "Reflected":
                status_class = "success"
            elif elem["agent_side"] == "Not Found":
                status_class = "missing-agent"
            else:
                status_class = "neutral"

            html_content += f"""
                <tr class="{status_class}">
                    <td>{idx}</td>
                    <td>{elem['agent_side']}</td>
                    <td>{elem['client_side']}</td>
                    <td>{elem['tag']}</td>
                    <td>{elem['type']}</td>
                    <td>{elem['name']}</td>
                    <td>{elem['id']}</td>
                    <td>{elem['alt_id']}</td>
                    <td>{elem['class']}</td>
                    <td>{elem['value']}</td>
                    <td>{elem['kollabuniqueid']}</td>
                    <td>{elem['status']}</td>
                    <td>{elem['reason']}</td>
                    
                  
                </tr>
            """

        html_content += """
            </table>
        </body>
        </html>
        """

        with open(filename, "w", encoding="utf-8") as f:
            f.write(html_content)

        print(f"✅ HTML report saved as '{filename}'")

    def page_state_changed(self, prev_state, current_state):
        """Compare two page states"""
        if not prev_state or not current_state:
            return False

        # Compare text content
        if prev_state["text_hash"] != current_state["text_hash"]:
            return True

        # Compare form fields
        prev_fields = prev_state["fields_state"]
        current_fields = current_state["fields_state"]

        # If different number of fields
        if len(prev_fields) != len(current_fields):
            return True

        # If any field values changed
        for field_id, prev_data in prev_fields.items():
            if field_id not in current_fields:
                return True
            if current_fields[field_id] != prev_data:
                return True

        return False

    def get_page_state(self, driver):
        """Create a fingerprint of the current page state"""
        try:
            # Get visible text checksum
            visible_text = driver.find_element(By.TAG_NAME, "body").text
            text_hash = hashlib.md5(visible_text.encode()).hexdigest()

            # Get form field states
            fields_state = {}
            inputs = driver.find_elements(By.CSS_SELECTOR, "input, select, textarea")
            for elem in inputs:
                try:
                    fields_state[
                        elem.get_attribute("id") or elem.get_attribute("name")
                    ] = {
                        "value": elem.get_attribute("value"),
                        "checked": elem.get_attribute("checked"),
                    }
                except:
                    continue

            return {"text_hash": text_hash, "fields_state": fields_state}

        except Exception as e:
            print(f"⚠️ Could not get page state: {e}")
            return None

    def find_agent_element_in_iframes(self, driver, selector):
        """
        Recursively search all frames/iframes (at any depth) for elements matching the selector.
        Returns a list of matching elements.
        """
        matched_elements = []

        def recursive_search(current_driver):
            # Search in the current frame
            try:
                elements = current_driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    matched_elements.extend(elements)
            except Exception:
                pass

            # Now search in all iframes within this frame
            try:
                iframes = current_driver.find_elements(By.TAG_NAME, "iframe")
                for idx, frame in enumerate(iframes):
                    try:
                        current_driver.switch_to.frame(frame)
                        recursive_search(current_driver)
                        current_driver.switch_to.parent_frame()
                    except Exception:
                        try:
                            current_driver.switch_to.parent_frame()
                        except Exception:
                            pass
                        continue
            except Exception:
                pass

        # Always start from default content
        driver.switch_to.default_content()
        recursive_search(driver)
        driver.switch_to.default_content()
        return matched_elements

    def fill_firstPage_in_order(self):
        if not hasattr(self, "agent_driver") or not hasattr(self, "share_driver"):
            raise Exception(
                "❌ Drivers not initialized. Did you call navigate_to_new_case first?"
            )

        driver = self.share_driver  # Always interact via client
        agent_driver = self.agent_driver

        element_report = []
        max_attempts = 1
        attempt = 0

        while attempt < max_attempts:
            attempt += 1
            print(f"🔄 Attempt {attempt}/{max_attempts}")
            try:
                while True:
                    prev_state = self.get_page_state(driver)

                    form_elements = driver.find_elements(
                        By.CSS_SELECTOR,
                        "input,label,button,div",
                    )

                    SKIP_ATTRIBUTES = {
                        "names": ["x", "ignore", "ddlCaseAction", "skip"],
                        "ids": ["x", "temp", "dontclick"],
                        "classes": ["disabled", "readonly"],
                    }

                    for i in range(len(form_elements)):
                        try:
                            current_elements = driver.find_elements(
                                By.CSS_SELECTOR,
                                "input,label,button,div",
                            )
                            if i >= len(current_elements):
                                continue

                            elem = current_elements[i]
                            tag = elem.tag_name.lower()
                            Nam = elem.get_attribute("name") or ""
                            typ = elem.get_attribute("type") or ""
                            clas = elem.get_attribute("class") or ""
                            valu = elem.get_attribute("value") or ""
                            Id = elem.get_attribute("id") or ""
                            Alt_id = elem.get_attribute("alt_id") or ""
                            Kollabid = elem.get_attribute("kollabuniqueid") or ""

                            label_text = ""
                            existing_value = elem.get_attribute("value") or ""
                            if typ == "radio" and elem.is_selected():
                                print(f"⏭️ Skipping already selected radio button: {elem.get_attribute('id')}")
                                continue
                            elif existing_value.strip() and existing_value.upper() not in ["MM", "DD", "YYYY", "YY"]:
                                print(f"⏭️ Skipping already filled input: {elem.get_attribute('id')}")
                                continue

                            if Id:
                                try:
                                    label = driver.find_element(
                                        By.XPATH, f"//label[@for='{Id}']"
                                    )
                                    label_text = label.text
                                except:
                                    pass
                                print(
                                    tag,
                                    Nam,
                                    typ,
                                    clas,
                                    valu,
                                    Id,
                                    Alt_id,
                                    Kollabid,
                                    label_text,
                                )
                            skip_by_attr = (
                                any(
                                    Nam.startswith(prefix)
                                    for prefix in SKIP_ATTRIBUTES["names"]
                                )
                                or any(
                                    Id.startswith(prefix)
                                    for prefix in SKIP_ATTRIBUTES["ids"]
                                )
                                or any(
                                    skip_class in clas
                                    for skip_class in SKIP_ATTRIBUTES["classes"]
                                )
                            )

                            if (
                                skip_by_attr
                                or Nam.startswith("x")
                                or Id.startswith("x")
                                or (tag == "input" and typ == "hidden")
                            ):
                                continue

                            driver.execute_script(
                                "arguments[0].style.outline='3px solid red'", elem
                            )

                            element_info = {
                                "tag": tag,
                                "type": typ,
                                "name": Nam,
                                "id": Id,
                                "alt_id": Alt_id,
                                "class": clas,
                                "value": valu,
                                "kollabuniqueid": Kollabid,
                                "status": "",
                                "reason": "",
                                "agent_side": "Unknown",
                                "client_side": "Displayed",
                            }

                            try:
                                if tag == "input" and typ == "text":
                                    self.handle_text_input(driver, elem)
                                    # elif tag == "label" and valu == "male":
                                    #     self.safe_click(driver, elem)
                                elif tag == "input" and typ == "email":
                                    self.handle_email_input(driver, elem)

                                elif tag == "input" and typ == "radio":
                                    # self.click_radio_by_value(driver, name="gender", value="female")
                                                                        
                                        is_selected = elem.is_selected()
                                        if not is_selected:
                                            try:
                                                elem.click()
                                                print(f"✅ Selected radio button: {elem.get_attribute('id') or elem.get_attribute('name')}")
                                                element_info["status"] = "interacted"
                                            except Exception as e:
                                                print(f"❌ Failed to select radio button: {e}")
                                                element_info["status"] = "error"
                                        else:
                                            print(f"⏭️ Radio button already selected: {elem.get_attribute('id') or elem.get_attribute('name')}")
                                            element_info["status"] = "skipped"



                                elif tag == "label" and valu == "No":
                                    self.safe_click(driver, elem)

                                elif tag == "label" and clas == "inline":
                                    self.safe_click(driver, elem)

                                elif tag == "label" and clas == "checkbox":
                                    self.handle_checkbox(driver, elem)

                                elif tag == "input" and typ == "tel":
                                    self.handle_phone_input(driver, elem)

                                elif tag == "button" and clas == "nextBtn":
                                    self.safe_click(driver, elem)



                                if typ == "radio":
                                    element_info["value"] = elem.get_attribute("value") if elem.is_selected() else ""
                                elif tag == "select":
                                    selected_option = Select(elem).first_selected_option
                                    element_info["value"] = selected_option.text
                                elif typ == "checkbox":
                                    element_info["value"] = "checked" if elem.is_selected() else "unchecked"
                                else:
                                    value = elem.get_attribute("value")
                                    if not value:
                                        value = elem.get_attribute("textContent") or elem.get_attribute("innerText") or ""
                                    element_info["value"] = value.strip()





                                element_info["status"] = "interacted"
                                element_info["reason"] = "Successfully interacted"

                            except Exception as e:
                                element_info["status"] = "not_interacted"
                                element_info["reason"] = str(e)

                            # ...existing code...
                            try:
                                selector_parts = []

                                if Nam:
                                    selector_parts.append(f"{tag}[name='{Nam}']")
                                if Id:
                                    selector_parts.append(f"{tag}#{Id}")
                                if Alt_id:
                                    selector_parts.append(f"{tag}[alt_id='{Alt_id}']")
                                if Kollabid:
                                    selector_parts.append(
                                        f"{tag}[kollabuniqueid='{Kollabid}']"
                                    )
                                if not selector_parts:
                                    selector_parts.append(tag)  # fallback

                                selector = ", ".join(selector_parts)
                                print(
                                    f"Searching agent with selector: {selector}"
                                )  # Debug

                                agent_elements = self.find_agent_element_in_iframes(
                                    agent_driver, selector
                                )
                                is_displayed = any(
                                    e.is_displayed() for e in agent_elements
                                )

                                if agent_elements:
                                    agent_val = (
                                        agent_elements[0].get_attribute("value") or ""
                                    )
                                    if valu.strip() == agent_val.strip():
                                        element_info["agent_side"] = "Reflected"
                                        element_info["reason"] = "Values match"
                                    else:
                                        element_info["agent_side"] = "Mismatch"
                                        element_info["reason"] = (
                                            f"Client='{valu}' vs Agent='{agent_val}'"
                                        )
                                else:
                                    element_info["agent_side"] = "Not Found"
                                    element_info["reason"] = (
                                        "Element not found on agent side"
                                    )
                            # ...existing code...
                            except Exception as check_error:
                                element_info["agent_side"] = f"Error: {check_error}"

                            element_report.append(element_info)
                            time.sleep(0.5)

                        except Exception as e:
                            print(f"⚠️ Element interaction error: {e}")
                            continue

                    current_state = self.get_page_state(driver)
                    if not self.page_state_changed(prev_state, current_state):
                        print("✅ No page changes detected, exiting loop")
                        break
                    else:
                        print("🔄 Page state changed, re-running interactions")
            except Exception as e:
                print(f"❌ Top-level error in fill_firstPage_in_order: {e}")

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.generate_html_report(
                element_report, f"ui_element_report_{timestamp}.html"
            )

    def setup_driver(self, with_extension=False):
        """Configure Chrome WebDriver with options and automatic extension loading"""
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # Add these new configurations for logging
        chrome_options.set_capability(
            "goog:loggingPrefs",
            {
                "browser": "ALL",  # Captures console.log, console.warn, console.error
                "performance": "ALL",  # Captures network and performance logs
                "driver": "ALL",  # Captures WebDriver logs
            },
        )

        # Additional recommended arguments for better log capture
        chrome_options.add_argument("--enable-logging")
        chrome_options.add_argument("--v=1")  # Basic verbose logging

        if with_extension:
            extension_path = "//home/admin1/Music/KollabRT Extension UniqueId 4/KollabRT Extension UniqueId"

            if os.path.isdir(extension_path):
                manifest_path = os.path.join(extension_path, "manifest.json")
                if os.path.exists(manifest_path):
                    chrome_options.add_argument(f"--load-extension={extension_path}")
                    chrome_options.add_argument(
                        f"--disable-extensions-except={extension_path}"
                    )
                    print("✅ Extension automatically loaded")
                else:
                    print(f"❌ Manifest.json not found in: {extension_path}")
            else:
                print(f"❌ Extension directory not found: {extension_path}")

        # Initialize with ChromeDriverManager
        # service = Service(ChromeDriverManager().install())
        # driver = webdriver.Chrome(service=service, options=chrome_options)

        if with_extension:
            # Open Google for verification instead of extensions page
            # driver.get("https://www.google.com/")

            print("\n" + "=" * 80)
            print("🛑 MANUAL VERIFICATION REQUIRED")
            print("=" * 80)
            print("Please verify the extension in the browser:")

            print("1. Click the extensions puzzle icon in the top-right corner")
            print("2. Ensure 'KollabRT' is visible and enabled (should be colored)")
            print("3. Check for any error indicators on the extension")
            print("4. Verify the extension functionality if possible")

        return webdriver.Chrome(options=chrome_options)

    def launching_Url(self, driver):
        driver.get("https://allstatehealth.com/get-a-quote/")

    def navigate_to_new_case(self, driver, timeout=5, poll_interval=1, new_window=True):
        """Navigate to new case creation page"""

        self.agent_driver = driver
        self.original_window = driver.current_window_handle  # Save agent window
        input("\n👉 Press ENTER after you login and send invatation " "")
        share_link = None
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                logs = driver.get_log("browser")
                for entry in logs:
                    message = entry.get("message", "")
                    if "lead_link:" in message:
                        match = re.search(
                            r"lead_link:\s*(https?://[^\s\"'>]+)", message
                        )
                        if match:
                            share_link = match.group(1)
                            print(f"Extracted lead link: {share_link}")
                            break
                if share_link:
                    break
                time.sleep(0.5)
            except Exception as e:
                print(f"⚠️ Error checking logs: {e}")
                continue
        input("\n👉 Press ENTER after you've sent the invite link to participants...")

        self.open_share_link_in_new_window(share_link)

        share_window_handle = self.share_driver.current_window_handle
        self.client_window = share_window_handle
        print(f"📍 Share window URL: {self.share_driver.current_url}")

        driver.switch_to.window(self.original_window)
        input("\n👉 Press ENTER after you've sent the invite link to participants...")

        wait = WebDriverWait(driver, 20)
        element = wait.until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="ab_control_div"]'))
        )
        element.click()
        print("✅ Clicked the element successfully!")
        input("\n👉 Press ENTER after you've sent the invite link to participants...")
        self.share_driver.switch_to.window(share_window_handle)
        print(f"📍 Share window URL: {self.share_driver.current_url}")
        print("🔄 Switched back to the share window")

    def open_share_link_in_new_window(self, share_link):
        self.share_driver = self.setup_driver()
        self.share_driver.get(share_link)
        self.client_window = self.share_driver.current_window_handle
        print("🆕 Opened share link in a new fresh Chrome window")

    def run_full_test(self):
        self.fill_firstPage_in_order()

    # After first page, interact with the next page and re-apply iframe highlighting


def main():
    tester = EAppsTester()
    driver = tester.setup_driver(with_extension=True)

    try:
        tester.launching_Url(driver)
        tester.navigate_to_new_case(driver)
        tester.run_full_test()
        print("\nTest execution completed successfully!")
    except Exception as e:
        print(f"\nTest execution error: {str(e)}")

    finally:
        if driver:
            while True:
                response = (
                    input("\nTesting complete. Close browser? (Y/N): ").strip().lower()
                )
                if response == "y":
                    driver.quit()
                    print("Browser closed.")
                    break
                elif response == "n":
                    print("Browser remains open. Press Enter to exit.")
                    input()
                    break
                else:
                    print("Invalid input. Please enter Y or N.")


if __name__ == "__main__":
    main()
