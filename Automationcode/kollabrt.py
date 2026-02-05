 #!/usr/bin/env python3

"""
KollabRT Screen Sharing Compatibility Tester

This script helps identify and fix UI compatibility issues when sharing websites
through the KollabRT Chrome extension.
"""

import os
import time
import json
import logging
import argparse
import cv2
import numpy as np  
import pyautogui
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
try:
    from webdriver_manager.chrome import ChromeDriverManager
    use_webdriver_manager = True
except ImportError:
    use_webdriver_manager = False
    print("Warning: webdriver_manager not found. Using system ChromeDriver.")
from sklearn.metrics import mean_squared_error

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class KollabRTCompatibilityTester:
    # Compatibility testing tool for websites shared through KollabRT
    
    
    def __init__(self, 
                 website_url, 
                 kollabrt_email="satish.satpal@acceltree.com", 
                 kollabrt_password="Abcd5555",
                 invite_emails=None,
                 remote_device_type="mobile", 
                 output_dir="test_results",
                 extension_path=None):
        """
        Initialize the KollabRT compatibility tester
        
        Args:
            website_url: The URL of the website to test
            kollabrt_email: Email for KollabRT account (default set to your email)
            kollabrt_password: Password for KollabRT account (default set to your password)
            invite_emails: List of email addresses to invite to screen sharing session
            remote_device_type: Type of remote device ("mobile", "tablet", or "desktop")
            output_dir: Directory to store results
            extension_path: Path to the KollabRT extension .crx file (optional)
        """
        self.website_url = website_url
        self.kollabrt_email = kollabrt_email
        self.kollabrt_password = kollabrt_password
        self.invite_emails = invite_emails or []
        self.device_type = remote_device_type
        self.output_dir = output_dir
        self.extension_path = extension_path
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.test_dir = os.path.join(output_dir, f"test_{self.timestamp}")
        self.report = {
            "url": website_url,
            "timestamp": self.timestamp,
            "remote_device_type": remote_device_type,
            "issues": [],
            "summary": {}
        }
        
        # Create output directory
        os.makedirs(self.test_dir, exist_ok=True)
        
        # Define device-specific configurations
        self.device_configs = {
            "mobile": {
                "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
                "viewport": (375, 812)  # iPhone X dimensions
            },
            "tablet": {
                "user_agent": "Mozilla/5.0 (iPad; CPU OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
                "viewport": (768, 1024)  # iPad dimensions
            },
            "desktop": {
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
                "viewport": (1920, 1080)
            }
        }

        self.ui_elements = [
             
                {"name": "scrollable", "selectors": [".scroll", ".overflow-auto", "[style*='overflow']", ".scrollable"],
                "mobile_issues": "Scrolling behavior differs on touch devices; momentum scrolling may not work in shared view"},
                {"name": "text_inputs", "selectors": ["input[type='text']", "textarea", ".form-control"],
                "mobile_issues": "Virtual keyboard may appear on mobile but not in shared view"},
                {"name": "date_pickers", "selectors": ["input[type='date']", ".datepicker", ".date-picker"], 
              "mobile_issues": "Date pickers often use native controls on mobile that differ from desktop"},
                {"name": "dropdowns", "selectors": ["select", ".dropdown", "[role='combobox']", ".custom-select"],
              "mobile_issues": "Dropdowns typically open differently on mobile and may use native UI"},
                {"name": "buttons", "selectors": ["button", ".btn", "input[type='submit']", "[role='button']"],
              "mobile_issues": "Touch targets should be larger on mobile; hover states work differently"},
                 {"name": "text_inputs", "selectors": ["input[type='text']", "textarea", ".form-control"],
              "mobile_issues": "Virtual keyboard may appear on mobile but not in shared view"},
                
         ]
        
        
        # List of UI elements to test with device-specific considerations
        # self.ui_elements = [

        #     {"name": "date_pickers", "selectors": ["input[type='date']", ".datepicker", ".date-picker"], 
        #      "mobile_issues": "Date pickers often use native controls on mobile that differ from desktop"},
        #     {"name": "dropdowns", "selectors": ["select", ".dropdown", "[role='combobox']", ".custom-select"],
        #      "mobile_issues": "Dropdowns typically open differently on mobile and may use native UI"},
        #     {"name": "scrollable", "selectors": [".scroll", ".overflow-auto", "[style*='overflow']", ".scrollable"],
        #      "mobile_issues": "Scrolling behavior differs on touch devices; momentum scrolling may not work in shared view"},
        #     {"name": "buttons", "selectors": ["button", ".btn", "input[type='submit']", "[role='button']"],
        #      "mobile_issues": "Touch targets should be larger on mobile; hover states work differently"},
        #     {"name": "text_inputs", "selectors": ["input[type='text']", "textarea", ".form-control"],
        #      "mobile_issues": "Virtual keyboard may appear on mobile but not in shared view"},
        #     {"name": "checkboxes", "selectors": ["input[type='checkbox']", ".checkbox", ".form-check-input"],
        #      "mobile_issues": "Custom checkboxes may render differently across devices"},
        #     {"name": "radio_buttons", "selectors": ["input[type='radio']", ".radio", ".form-check-input[type='radio']"],
        #      "mobile_issues": "Custom radio buttons may render differently across devices"},
        #     {"name": "fixed_elements", "selectors": [".fixed", ".sticky", "[style*='position: fixed']", ".navbar-fixed"],
        #      "mobile_issues": "Fixed positioning can behave differently on mobile, especially with virtual keyboards"},
        #     {"name": "hover_elements", "selectors": [".hover", "[data-toggle='tooltip']", ".tooltip", "[title]"],
        #      "mobile_issues": "Hover effects don't exist on touch devices and require alternative interactions"},
        #     {"name": "modals", "selectors": [".modal", ".dialog", "[role='dialog']", ".popup"],
        #      "mobile_issues": "Modals may render differently or be difficult to close on mobile devices"},
        #     {"name": "responsive_elements", "selectors": [".d-none", ".d-md-block", ".d-lg-none", ".col-md", ".hidden-xs"],
        #      "mobile_issues": "Elements that appear/disappear based on media queries may not match in shared view"}
        # ]

    # def setup_browser(self, with_extension=False):
    #     """
    #     Set up Chrome browser with a clean profile

    #     """
    #     options = Options()
        
    #     # Add additional options for automation
    #     options.add_argument("--start-maximized")
        
    #     # Create a unique profile for this test run to ensure a clean start
    #     profile_dir = f"./chrome_profile_{self.timestamp}"
    #     options.add_argument(f"--user-data-dir={profile_dir}")
        
    #     # Block notifications
    #     options.add_experimental_option("prefs", {
    #         "profile.default_content_setting_values.notifications": 2
    #     })
        
    #     # Create the browser instance
    #     if use_webdriver_manager:
    #         driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    #     else:
    #         driver = webdriver.Chrome(options=options)
    #     driver.implicitly_wait(10)
        
    #     return driver

    def setup_browser(self, with_extension=True):
        """
        Set up Chrome browser with optional extension and clean user profile
        """
        options = Options()
        options.add_argument("--start-maximized")

        # Unique Chrome profile
        profile_dir = f"./chrome_profile_{self.timestamp}"
        options.add_argument(f"--user-data-dir={profile_dir}")

        # Disable notifications
        options.add_experimental_option("prefs", {
            "profile.default_content_setting_values.notifications": 2
        })

        # Add extension if requested
        if with_extension:
            extension_path = '/home/admin1/Documents/mk/KollabRT Extension UniqueId 34/KollabRT Extension UniqueId'
            if os.path.exists(extension_path):
                options.add_argument(f"--load-extension={extension_path}")
            else:
                print("Extension path does not exist:", extension_path)

        # Initialize WebDriver
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        driver.implicitly_wait(10)
        
        return driver
    
    def setup_device_simulator(self):
        """
        Set up a browser to simulate the remote device view
        """
        options = Options()
        device_config = self.device_configs[self.device_type]
        
        # Set user agent for device simulation
        options.add_argument(f"user-agent={device_config['user_agent']}")
        
        # Optional: Enable device emulation
        mobile_emulation = {
            "deviceMetrics": {
                "width": device_config['viewport'][0],
                "height": device_config['viewport'][1],
                "pixelRatio": 3.0
            }
        }
        if self.device_type in ["mobile", "tablet"]:
            options.add_experimental_option("mobileEmulation", mobile_emulation)
        
        # Create the simulator browser instance
        if use_webdriver_manager:
            sim_driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        else:
            sim_driver = webdriver.Chrome(options=options)
            
        sim_driver.set_window_size(device_config['viewport'][0], device_config['viewport'][1])
        
        return sim_driver
    
    def install_kollabrt_extension(self, driver):
        """
        Install KollabRT extension from Chrome Web Store if needed
        """
        logger.info("Installing KollabRT extension from Chrome Web Store...")
        
        # Navigate to the extension page
        driver.get("https://chromewebstore.google.com/detail/kollabrt/mikoaacjekkogbflkhbfclpcmdcebifi")
        
        try:
            # Wait for the "Add to Chrome" button and click it
            add_button = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".e-f-o"))
            )
            add_button.click()
            
            # Wait for the confirmation dialog and accept
            confirm_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "[aria-label='Add extension']"))
            )
            confirm_button.click()
            
            # Wait for extension to be installed
            time.sleep(5)
            
            # Close newly opened tabs if any
            original_handle = driver.current_window_handle
            for handle in driver.window_handles:
                if handle != original_handle:
                    driver.switch_to.window(handle)
                    driver.close()
            
            driver.switch_to.window(original_handle)
            logger.info("KollabRT extension installed successfully")
            
        except TimeoutException:
            logger.error("Timed out while trying to install KollabRT extension")
            return False
        except Exception as e:
            logger.error(f"Error installing KollabRT extension: {e}")
            return False
            
        return True
    
    def login_to_kollabrt(self, driver):
        """
        Load the target website and log in to KollabRT
        """
        try:
            logger.info("Loading the target website first")
            # First load the target website (important for KollabRT to work properly)
            driver.get(self.website_url)
            time.sleep(3)  # Wait for page to load
            
            # Now open KollabRT in a new tab
            print("\n===== KOLLABRT LOGIN =====")
            print("Please follow these steps:")
            print("1. Click on the KollabRT extension icon in your browser")
            print("2. Login with these credentials:")
            print(f"   Email: {self.kollabrt_email}")
            print(f"   Password: {self.kollabrt_password}")
            print("3. Press ENTER once you've successfully logged in...")
            input()
            
            # Assume login was successful if user confirms
            logger.info("User confirmed successful login to KollabRT")
            
            # Ask if already in the dashboard
            print("\nAre you now on the KollabRT dashboard/home screen? (y/n)")
            on_dashboard = input().lower() == 'y'
            
            if on_dashboard:
                # If on dashboard, switch back to the website tab
                if len(driver.window_handles) > 1:
                    driver.switch_to.window(driver.window_handles[0])
                    logger.info("Switched back to website tab")
                else:
                    # If not, navigate back to website
                    driver.get(self.website_url)
                    time.sleep(2)
            
            return True
            
        except Exception as e:
            logger.error(f"Error during KollabRT login process: {e}")
            
            # Ask if login was successful despite the error
            print("\nWere you able to successfully log in to KollabRT? (y/n)")
            response = input().lower()
            return response == 'y'
    
    def start_screen_sharing_and_invite(self, driver):
        """
        Start a screen sharing session with KollabRT and invite users
        """
        try:
            # Ensure we're on the target website
            if self.website_url not in driver.current_url:
                driver.get(self.website_url)
                logger.info(f"Navigated to website: {self.website_url}")
                time.sleep(3)  # Wait for page to load
            
            # Guide the user to start sharing through KollabRT
            print("\n===== START SCREEN SHARING =====")
            print("Please follow these steps to start screen sharing:")
            print("1. Click on the KollabRT extension icon in your browser")
            print("2. Click on 'New Session' or 'Start Sharing'")
            print("3. Allow any permission prompts that appear")
            print("4. Press ENTER once the sharing session has started...")
            input()
            
            # Now handle invitations
            if self.invite_emails:
                print("\n===== INVITE USERS =====")
                print(f"Please invite these users to your KollabRT session:")
                for email in self.invite_emails:
                    print(f"- {email}")
                print("Press ENTER once you've sent the invitations...")
                input()
            else:
                # Get the share link
                print("\nPlease copy the share link from KollabRT and paste it here:")
                share_link = input().strip()
                if share_link:
                    print(f"\nShare this link with users you want to invite: {share_link}")
                
            print("\n===== WAITING FOR USERS =====")
            print("Waiting for users to join the session...")
            print("Press ENTER once at least one user has joined...")
            input()
            
            logger.info("Screen sharing session started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error starting screen sharing: {e}")
            
            # Ask if sharing was started despite the error
            print("\nWere you able to start the screen sharing session? (y/n)")
            response = input().lower()
            return response == 'y'
    
    def _invite_user(self, driver, email):
        """
        Invite a user to the KollabRT session
        """
        try:
            # Look for an "Invite" or "Add User" button
            invite_selectors = [
                ".invite-button", 
                "button:contains('Invite')", 
                "button:contains('Add User')",
                "[data-testid='invite-button']",
                ".invite-user-btn"
            ]
            
            for selector in invite_selectors:
                try:
                    invite_button = driver.find_element(By.CSS_SELECTOR, selector)
                    invite_button.click()
                    logger.info(f"Clicked on invite button with selector: {selector}")
                    break
                except:
                    continue
            
            # Wait for invite dialog to appear
            time.sleep(2)
            
            # Look for email input field
            email_input_selectors = [
                "input[type='email']",
                "input[placeholder*='email']",
                "input[placeholder*='Email']",
                ".invite-email-input"
            ]
            
            for selector in email_input_selectors:
                try:
                    email_input = driver.find_element(By.CSS_SELECTOR, selector)
                    email_input.clear()
                    email_input.send_keys(email)
                    logger.info(f"Entered email: {email}")
                    break
                except:
                    continue
            
            # Click send/invite button
            send_selectors = [
                "button:contains('Send')",
                "button:contains('Invite')",
                "button[type='submit']",
                ".send-invite-button"
            ]
            
            for selector in send_selectors:
                try:
                    send_button = driver.find_element(By.CSS_SELECTOR, selector)
                    send_button.click()
                    logger.info(f"Sent invitation to: {email}")
                    break
                except:
                    continue
            
            # Wait for confirmation and close any dialogs
            time.sleep(2)
            
        except Exception as e:
            logger.error(f"Error inviting user {email}: {e}")
    
    def _get_share_link(self, driver):
        """
        Get the share link for the KollabRT session
        """
        try:
            # Look for share link elements
            link_selectors = [
                ".share-link", 
                "input[value*='kollabrt.com']",
                "[data-testid='share-link']",
                ".session-link"
            ]
            
            for selector in link_selectors:
                try:
                    link_element = driver.find_element(By.CSS_SELECTOR, selector)
                    share_link = link_element.get_attribute("value") or link_element.text
                    
                    if share_link and ("kollabrt.com" in share_link or "https://" in share_link):
                        logger.info(f"Found share link: {share_link}")
                        return share_link
                except:
                    continue
            
            # If no link found, look for copy link button and simulate clicking it
            copy_selectors = [
                "button:contains('Copy Link')",
                "button[title*='Copy']",
                ".copy-link-button"
            ]
            
            for selector in copy_selectors:
                try:
                    copy_button = driver.find_element(By.CSS_SELECTOR, selector)
                    copy_button.click()
                    logger.info("Clicked copy link button")
                    
                    # Try to get link from clipboard (this may not work due to browser security)
                    print("\nLink has been copied to clipboard.")
                    print("Please paste the session link here:")
                    return input().strip()
                except:
                    continue
            
            # If automated methods fail, ask the user
            print("\nCouldn't automatically find the share link.")
            print("Please copy the session link and paste it here:")
            return input().strip()
            
        except Exception as e:
            logger.error(f"Error getting share link: {e}")
            return None
    
    def run_test(self):
        """
        Run the compatibility test with KollabRT - with improved region selection
        """
        logger.info(f"Starting KollabRT compatibility test for {self.website_url}")
        
        # Set up the browser with a fresh profile
        # host_driver = self.setup_browser()
        host_driver = self.setup_browser(with_extension=True)
        try:
            '''
            # Step 1: Install KollabRT extension if needed
            print("\n===== STEP 1: INSTALL KOLLABRT EXTENSION =====")
            print("First, let's install the KollabRT extension from Chrome Web Store:")
            
            # Navigate to KollabRT extension in Chrome Web Store
            host_driver.get("https://chromewebstore.google.com/detail/kollabrt/mikoaacjekkogbflkhbfclpcmdcebifi")
            logger.info("Navigated to KollabRT extension page")
            time.sleep(3)  # Wait for page to load
            
            print("1. Click on the 'Add to Chrome' button")
            print("2. Click 'Add extension' in the popup dialog")
            print("3. Press ENTER once the extension is installed...")
            input()
            '''
            # self.installExtension()
            time.sleep(2)
            print('123123')
            # Step 2: Load the target website
            host_driver.get(self.website_url)
            logger.info(f"Loaded website: {self.website_url}")
            time.sleep(5)  # Wait for page to load
            print("\n===== STEP 2: LOGGING IN TO KOLLABRT 1 =====")

            js_code = """
                const loginData = { emailId: 'ABC@GMAIL.COM', password: 'abcd5555' };
                if (typeof intialSetupForExtension === 'function') {
                    intialSetupForExtension();
                } else {
                    console.log("Function not found");
                }
            """
            host_driver.execute_script(js_code)

            print("\n===== STEP 2: LOGGING IN TO KOLLABRT =====")
            print("Please follow these steps:")
            print("1. Click on the KollabRT extension icon in your browser toolbar")
            print(f"2. Login with: {self.kollabrt_email} / {self.kollabrt_password}")
            # print("3. Press ENTER once logged in...")
            # input()
            
            # Step 3: Start screen sharing
            print("\n===== STEP 3: START SCREEN SHARING =====")
            print("Now let's start a screen sharing session:")
            print("1. Click on the KollabRT extension icon again")
            print("2. Click on 'New Session' or 'Start Screen Share'")
            print("3. Allow any permission prompts that appear")
            print("4. Press ENTER once the sharing session has started...")
            input()
            
            # Step 4: Invite users if needed
            if self.invite_emails:
                print("\n===== STEP 4: INVITE USERS =====")
                print(f"Please invite these users to your KollabRT session:")
                for email in self.invite_emails:
                    print(f"- {email}")
                print("Press ENTER once you've sent the invitations...")
                input()
            else:
                # Get the share link
                print("\n===== STEP 4: SHARE SESSION LINK =====")
                print("Please copy the share link from KollabRT and paste it here,")
                print("or just press ENTER if you don't want to record the link:")
                share_link = input().strip()
                if share_link:
                    print(f"\nShare this link with users you want to invite: {share_link}")
            
            # Step 5: Wait for users to join
            print("\n===== STEP 5: WAITING FOR USERS =====")
            print("Waiting for at least one user to join the session...")
            print("Press ENTER once at least one user has joined...")
            input()
            
            # Step 6: Define the shared screen region - with selection options
            print("\n===== STEP 6: SELECT SHARED SCREEN REGION =====")
            print("We'll now select the area of your screen showing the shared view.")
            
            # Take a full screenshot to select from
            full_screenshot = os.path.join(self.test_dir, "full_screen.png")
            pyautogui.screenshot(full_screenshot)
            
            # Let user choose the selection method
            print("\nChoose how you want to select the region:")
            print("1. Using OpenCV window (click and drag)")
            print("2. Using mouse positions (click at corners)")
            print("3. Enter coordinates manually")
            print("4. Use default region")
            
            selection_choice = input("Enter your choice (1-4): ").strip()
            
            if selection_choice == '1':
                # Try OpenCV selection
                shared_region = self._select_screen_region()
            elif selection_choice == '2':
                # Use PyAutoGUI position selection
                shared_region = self._select_screen_region_with_pyautogui()
            elif selection_choice == '3':
                # Manual coordinates
                try:
                    print("Enter the X coordinate of the top-left corner:")
                    x = int(input().strip())
                    print("Enter the Y coordinate of the top-left corner:")
                    y = int(input().strip())
                    print("Enter the width of the region:")
                    w = int(input().strip())
                    print("Enter the height of the region:")
                    h = int(input().strip())
                    shared_region = (x, y, w, h)
                except:
                    print("Invalid input. Using default region.")
                    shared_region = (0, 0, 800, 600)
            else:
                # Default region
                print("Using default region (0, 0, 800, 600).")
                shared_region = (0, 0, 800, 600)
            
            # Crop the full screenshot to the selected region
            shared_view = self._crop_screenshot(full_screenshot, shared_region)
            
            # Show region selection results
            print(f"\nSelected region: x={shared_region[0]}, y={shared_region[1]}, width={shared_region[2]}, height={shared_region[3]}")
            print(f"Cropped image saved to: {shared_view}")
            
            # Step 7: Test UI Elements
            print("\n===== STEP 7: TESTING UI ELEMENTS =====")
            print("We'll now test various UI elements on the website.")
            print("For each element, you'll see instructions and then we'll capture screenshots.")
            
            # Initialize report structure
            self.report["shared_region"] = shared_region
            self.report["issues"] = []
            
            # Add initial screenshot to report
            self.report["issues"].append({
                "type": "initial_rendering",
                "description": "Initial rendering of the shared view",
                "screenshots": {
                    "shared_view": shared_view
                }
            })
            
            # Test each UI element type
            for element_type in self.ui_elements:
                print(f"\n----- TESTING {element_type['name'].upper()} -----")
                
                # Find elements matching the selectors
                found_elements = False
                
                for selector in element_type["selectors"]:
                    try:
                        # Find elements in the host browser
                        elements = host_driver.find_elements(By.CSS_SELECTOR, selector)
                        
                        if not elements:
                            continue
                            
                        found_elements = True
                        logger.info(f"Found {len(elements)} {element_type['name']} elements with selector: {selector}")
                        
                        # Test up to 2 elements of each type
                        for idx, element in enumerate(elements[:2]):
                            try:
                                # Scroll element into view
                                host_driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
                                time.sleep(1)
                                
                                # Highlight the element
                                host_driver.execute_script("""
                                    var element = arguments[0];
                                    var original_style = element.getAttribute('style') || '';
                                    element.setAttribute('style', original_style + '; border: 3px solid red; background-color: yellow; z-index: 10000;');
                                    setTimeout(function() {
                                        element.setAttribute('style', original_style);
                                    }, 5000);
                                """, element)
                                
                                # Capture before interaction state
                                print(f"\nTesting {element_type['name']} element {idx+1}")
                                print(f"Element has been highlighted in red/yellow")
                                # print("Press ENTER to capture the 'before interaction' state...")
                                # input()
                                
                                # Capture full screen for before state
                                before_screenshot = os.path.join(self.test_dir, f"before_{element_type['name']}_{idx}.png")
                                pyautogui.screenshot(before_screenshot)
                                before_shared = self._crop_screenshot(before_screenshot, shared_region)
                                
                                # Interact with the element
                                self._interact_with_element(host_driver, element, element_type["name"])
                                time.sleep(3)  # Wait for interaction to take effect
                                
                                # Capture after state in host browser
                                host_after_screenshot = os.path.join(self.test_dir, f"host_after_{element_type['name']}_{idx}.png")
                                host_driver.save_screenshot(host_after_screenshot)
                                
                                # Capture after state in shared view
                                print("Now look at how the element behaves in the shared view")
                                # print("Press ENTER to capture the 'after interaction' state...")
                                # input()
                                
                                # Capture full screen for after state
                                after_screenshot = os.path.join(self.test_dir, f"after_{element_type['name']}_{idx}.png")
                                pyautogui.screenshot(after_screenshot)
                                after_shared = self._crop_screenshot(after_screenshot, shared_region)
                                
                                # Add to report
                                self.report["issues"].append({
                                    "type": f"{element_type['name']}_interaction",
                                    "description": f"{element_type['name']} element {idx} interaction",
                                    "selector": selector,
                                    "screenshots": {
                                        "before": before_shared,
                                        "after": after_shared
                                    }
                                })
                                
                                # Ask for any observed issues
                                # print("\nDid you notice any issues with this element in the shared view? (y/n)")
                                # if input().lower() == 'y':
                                #     print("Please describe the issue you observed:")
                                #     issue_description = input()
                                #     self.report["issues"][-1]["user_observed_issue"] = issue_description
                                
                            except Exception as e:
                                logger.error(f"Error testing {element_type['name']} element {idx}: {e}")
                        
                        # If we found and tested elements with this selector, move to next element type
                        if elements:
                            break
                            
                    except Exception as e:
                        logger.error(f"Error finding elements with selector {selector}: {e}")
                
                if not found_elements:
                    logger.info(f"No {element_type['name']} elements found on the page")
                    print(f"No {element_type['name']} elements found on this page.")
            
            # Generate report
            print("\n===== GENERATING REPORT =====")
            report, report_file = self._generate_report()
            
            return report, report_file
            
        finally:
            # Clean up
            print("\n===== TEST COMPLETE =====")
            print("Closing browser windows...")
            host_driver.quit()
    
    def _select_screen_region(self):
        """
        Let the user select a region of the screen with better visibility and instructions
        """
        print("\nPreparing to capture region selection...")
        
        # Take a screenshot for selection
        temp_screenshot = os.path.join(self.test_dir, "temp_for_selection.png")
        pyautogui.screenshot(temp_screenshot)
        print("Screenshot captured for selection.")
        
        # Try to bring selection window to front
        try:
            # Read the screenshot
            img = cv2.imread(temp_screenshot)
            if img is None:
                print("Error: Could not load screenshot for selection. Using default region.")
                return (0, 0, 800, 600)
            
            # Create a smaller version of the image to make selection easier
            h, w = img.shape[:2]
            scale_factor = min(1.0, 1200 / max(w, h))  # Scale down if too big
            img_small = cv2.resize(img, (0, 0), fx=scale_factor, fy=scale_factor)
            
            # Add visible instructions directly on the image
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.putText(img_small, "CLICK AND DRAG to select region", (10, 30), font, 1, (0, 0, 255), 2)
            cv2.putText(img_small, "Press ENTER when done", (10, 70), font, 1, (0, 0, 255), 2)
            cv2.putText(img_small, "Press 'c' to cancel", (10, 110), font, 1, (0, 0, 255), 2)
            
            # Save the modified image
            instruction_img = os.path.join(self.test_dir, "selection_with_instructions.png")
            cv2.imwrite(instruction_img, img_small)
            
            print("\n*** IMPORTANT: Selection window should open now ***")
            print("If you don't see a window titled 'Select Region', look for it in your taskbar or other desktops.")
            print("To make this window visible, try Alt+Tab or clicking on your taskbar icons.")
            print("If you still can't see it, we'll use a default region instead.")
            
            # Create a named window and try to bring it to front
            window_name = "Select Region"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            
            # Give user a chance to find the window
            print("\nPress ENTER when you're ready to proceed with selection...")
            input()
            
            # Show image and wait for ROI selection
            cv2.imshow(window_name, img_small)
            cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)  # Try to make window topmost
            
            # Let user know what to do
            print("\nIn the 'Select Region' window:")
            print("1. Click and drag to select the area showing the shared screen")
            print("2. Press ENTER or SPACE to confirm your selection")
            print("3. Press 'c' to cancel and use default region")
            
            # Select ROI
            roi = cv2.selectROI(window_name, img_small, False, False)
            cv2.destroyAllWindows()
            
            # Scale ROI back to original image size
            x, y, w, h = roi
            x = int(x / scale_factor)
            y = int(y / scale_factor)
            w = int(w / scale_factor)
            h = int(h / scale_factor)
            
            # Validate selection
            if w <= 5 or h <= 5:
                print("Selection too small or invalid. Using default region.")
                return (0, 0, 800, 600)
            
            # Show the selected region info
            print(f"\nSelected region: x={x}, y={y}, width={w}, height={h}")
            
            return (x, y, w, h)
            
        except Exception as e:
            print(f"Error during region selection: {e}")
            print("Using default region instead.")
            return (0, 0, 800, 600)
            
        finally:
            # Clean up
            try:
                cv2.destroyAllWindows()
            except:
                pass
    
    def _select_screen_region_with_pyautogui(self):
        """
        Let the user select a region using PyAutoGUI's built-in functions
        """
        try:
            import pyautogui
            
            print("\n===== REGION SELECTION =====")
            print("You will now select the shared screen region:")
            print("1. Position your mouse at the TOP-LEFT corner of the shared view")
            print("2. Press ENTER when your mouse is positioned")
            input()
            
            # Get top-left position
            tl_x, tl_y = pyautogui.position()
            print(f"Top-left position recorded: ({tl_x}, {tl_y})")
            
            print("\nNow:")
            print("3. Move your mouse to the BOTTOM-RIGHT corner of the shared view")
            print("4. Press ENTER when your mouse is positioned")
            input()
            
            # Get bottom-right position
            br_x, br_y = pyautogui.position()
            print(f"Bottom-right position recorded: ({br_x}, {br_y})")
            
            # Calculate region
            x = min(tl_x, br_x)
            y = min(tl_y, br_y)
            w = abs(br_x - tl_x)
            h = abs(br_y - tl_y)
            
            # Validate region
            if w < 10 or h < 10:
                print("Selected region is too small. Using default region.")
                return (0, 0, 800, 600)
            
            print(f"\nSelected region: x={x}, y={y}, width={w}, height={h}")
            return (x, y, w, h)
            
        except Exception as e:
            print(f"Error during region selection: {e}")
            print("Using default region instead.")
            return (0, 0, 800, 600)

    def _crop_screenshot(self, screenshot_path, region):
        """
        Crop a screenshot to the specified region
        """
        try:
            img = Image.open(screenshot_path)
            x, y, w, h = region
            
            # Make sure w and h are not zero or negative
            if w <= 0 or h <= 0:
                logger.error(f"Invalid region dimensions: width={w}, height={h}")
                return screenshot_path
            
            cropped = img.crop((x, y, x+w, y+h))
            
            # Save the cropped image with error handling
            cropped_path = screenshot_path.replace(".png", f"_cropped_{x}_{y}_{w}_{h}.png")
            try:
                cropped.save(cropped_path, "PNG")
            except Exception as e:
                logger.error(f"Error saving cropped image with PIL: {e}")
                # Try alternative method with OpenCV
                cropped_cv = np.array(cropped)
                # Convert RGB to BGR (for OpenCV)
                cropped_cv = cropped_cv[:, :, ::-1].copy() if len(cropped_cv.shape) == 3 else cropped_cv
                cv2.imwrite(cropped_path, cropped_cv)
                
            return cropped_path
        
        except Exception as e:
            logger.error(f"Error in _crop_screenshot: {e}")
            # Return the original screenshot in case of error
            return screenshot_path
    
    def _create_comparison_image(self, img1_path, img2_path, output_filename, label1="Image 1", label2="Image 2"):
        """
        Create a side-by-side comparison of two images with labels
        """
        try:
            # Load images
            img1 = cv2.imread(img1_path)
            img2 = cv2.imread(img2_path)
            
            if img1 is None or img2 is None:
                logger.error(f"Failed to load images for comparison: {img1_path} or {img2_path}")
                return None
            
            # Get dimensions
            h1, w1 = img1.shape[:2]
            h2, w2 = img2.shape[:2]
            
            # Resize to have the same height
            target_h = min(h1, h2, 800)  # Cap at 800px height to keep it manageable
            ratio1 = target_h / h1
            ratio2 = target_h / h2
            
            new_w1 = int(w1 * ratio1)
            new_w2 = int(w2 * ratio2)
            
            img1 = cv2.resize(img1, (new_w1, target_h))
            img2 = cv2.resize(img2, (new_w2, target_h))
            
            # Create side-by-side comparison
            comparison = np.zeros((target_h + 40, new_w1 + new_w2 + 10, 3), dtype=np.uint8)
            comparison.fill(255)  # White background
            
            # Add images
            comparison[40:target_h+40, 0:new_w1] = img1
            comparison[40:target_h+40, new_w1+10:new_w1+10+new_w2] = img2
            
            # Convert to PIL to add text
            pil_img = Image.fromarray(cv2.cvtColor(comparison, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            try:
                # Try to load a font
                font = ImageFont.truetype("arial.ttf", 16)
            except:
                # Fall back to default
                font = ImageFont.load_default()
            
            # Add labels
            draw.text((new_w1//2 - 50, 10), label1, fill=(0, 0, 0), font=font)
            draw.text((new_w1 + new_w2//2 - 50 + 10, 10), label2, fill=(0, 0, 0), font=font)
            
            # Save the comparison
            comparison_path = os.path.join(self.test_dir, output_filename)
            comparison_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            cv2.imwrite(comparison_path, comparison_cv)
            
            return comparison_path
            
        except Exception as e:
            logger.error(f"Error creating comparison image: {e}")
            return None
    
    def _test_responsive_layouts(self, host_driver, sim_driver, shared_region):
        """
        Test responsive layout at different viewport widths
        """
        print("\n======== TESTING RESPONSIVE LAYOUTS ========")
        
        # Widths to test (common breakpoints)
        widths = [375, 768, 1024]
        
        for width in widths:
            # Skip if width is larger than the device's max width
            if width > self.device_configs[self.device_type]['viewport'][0]:
                continue
                
            print(f"\nTesting responsive layout at width: {width}px")
            
            # Set simulator to the target width
            sim_driver.set_window_size(width, self.device_configs[self.device_type]['viewport'][1])
            time.sleep(1)
            
            # Take screenshots of simulator
            width_sim_screenshot = os.path.join(self.test_dir, f"simulator_{width}px.png")
            sim_driver.save_screenshot(width_sim_screenshot)
            
            # Ask user to resize the window in the shared view if possible
            print(f"1. Please try to resize the browser window in KollabRT to approximately {width}px width")
            print("2. Press ENTER when ready to capture the shared view...")
            input()
            
            # Capture full screen
            full_screenshot = os.path.join(self.test_dir, f"full_screen_{width}px.png")
            pyautogui.screenshot(full_screenshot)
            

            # Crop to shared view region
            shared_view = self._crop_screenshot(full_screenshot, shared_region)
            
            # Create comparison
            comparison_path = self._create_comparison_image(
                width_sim_screenshot,
                shared_view,
                f"responsive_comparison_{width}px.png",
                f"Expected at {width}px",
                "Shared View"
            )
            
            # Add to report
            self.report["issues"].append({
                "type": "responsive_layout",
                "description": f"Responsive layout comparison at {width}px width",
                "width": width,
                "screenshots": {
                    "simulator": width_sim_screenshot,
                    "shared": shared_view,
                    "comparison": comparison_path
                }
            })
            
        # Reset simulator to original size
        sim_driver.set_window_size(
            self.device_configs[self.device_type]['viewport'][0],
            self.device_configs[self.device_type]['viewport'][1]
        )
    
    def _test_interactive_elements(self, host_driver, sim_driver, shared_region):
        """
        Test various interactive UI elements
        """
        for element_type in self.ui_elements:
            print(f"\n======== TESTING {element_type['name'].upper()} ========")
            
            if 'mobile_issues' in element_type and element_type['mobile_issues']:
                print(f"Note: {element_type['mobile_issues']}")
            
            # Search for elements matching the selectors
            found_elements = False
            
            for selector in element_type["selectors"]:
                try:
                    # Find elements in the host browser
                    host_elements = host_driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    # Find elements in the simulator
                    sim_elements = sim_driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    if not host_elements and not sim_elements:
                        continue
                        
                    found_elements = True
                    
                    # Determine which elements to test (prefer host browser elements)
                    elements = host_elements if host_elements else sim_elements
                    source_driver = host_driver if host_elements else sim_driver
                    source_label = "host" if host_elements else "simulator"
                    
                    logger.info(f"Found {len(elements)} {element_type['name']} elements with selector: {selector}")
                    
                    # Test up to 2 elements of each type
                    for idx, element in enumerate(elements[:2]):
                        try:
                            # Scroll element into view
                            source_driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
                            time.sleep(1)
                            
                            # Highlight the element
                            source_driver.execute_script("""
                                var element = arguments[0];
                                var original_style = element.getAttribute('style') || '';
                                element.setAttribute('style', original_style + '; border: 3px solid red; background-color: yellow; z-index: 10000;');
                                setTimeout(function() {
                                    element.setAttribute('style', original_style);
                                }, 5000);
                            """, element)
                            
                            # Take screenshot of the element in source browser
                            source_screenshot = os.path.join(self.test_dir, f"{source_label}_{element_type['name']}_{idx}_highlighted.png")
                            source_driver.save_screenshot(source_screenshot)
                            
                            # Capture before interaction state
                            print(f"\nTesting {element_type['name']} element {idx+1}")
                            print(f"Element has been highlighted in the {source_label} browser")
                            print("Look for the corresponding element in the KollabRT shared view")
                            # print("Press ENTER to capture the 'before interaction' state...")
                            # input()
                            
                            # Capture full screen for before state
                            before_screenshot = os.path.join(self.test_dir, f"full_before_{element_type['name']}_{idx}.png")
                            pyautogui.screenshot(before_screenshot)
                            before_shared = self._crop_screenshot(before_screenshot, shared_region)
                            
                            # Interact with the element
                            self._interact_with_element(source_driver, element, element_type["name"])
                            time.sleep(1)  # Wait for interaction to take effect
                            
                            # Capture after state in source browser
                            after_source_screenshot = os.path.join(self.test_dir, f"{source_label}_after_{element_type['name']}_{idx}.png")
                            source_driver.save_screenshot(after_source_screenshot)
                            
                            # Capture after state in shared view
                            print("Now interact with the same element in the KollabRT shared view")
                            # print("Press ENTER to capture the 'after interaction' state...")
                            # input()
                            
                            # Capture full screen for after state
                            after_screenshot = os.path.join(self.test_dir, f"full_after_{element_type['name']}_{idx}.png")
                            pyautogui.screenshot(after_screenshot)
                            after_shared = self._crop_screenshot(after_screenshot, shared_region)
                            
                            # Create comparisons
                            before_comparison = self._create_comparison_image(
                                source_screenshot,
                                before_shared,
                                f"{element_type['name']}_{idx}_before_comparison.png",
                                f"{source_label.capitalize()} View (Highlighted)",
                                "Shared View Before Interaction"
                            )
                            
                            after_comparison = self._create_comparison_image(
                                after_source_screenshot,
                                after_shared,
                                f"{element_type['name']}_{idx}_after_comparison.png",
                                f"{source_label.capitalize()} View After",
                                "Shared View After"
                            )
                            
                            # Add to report
                            self.report["issues"].append({
                                "type": f"{element_type['name']}_interaction",
                                "description": f"{element_type['name']} element {idx} interaction comparison",
                                "selector": selector,
                                "screenshots": {
                                    "before_comparison": before_comparison,
                                    "after_comparison": after_comparison
                                }
                            })
                            
                        except Exception as e:
                            logger.error(f"Error testing {element_type['name']} element {idx}: {e}")
                    
                    # If we found and tested elements with this selector, move to next element type
                    if elements:
                        break
                        
                except Exception as e:
                    logger.error(f"Error finding elements with selector {selector}: {e}")
            
            if not found_elements:
                logger.info(f"No {element_type['name']} elements found on the page")
    
    def _interact_with_element(self, driver, element, element_type):
        """
        Interact with an element based on its type
        """
        try:
            if element_type == "date_pickers":
                # For date pickers, click and try to enter a date
                element.click()
                time.sleep(1)
                try:
                    element.send_keys("2023-06-15")
                except:
                    # Some date pickers open a calendar dialog instead
                    # Try to click a date in the dialog if it appears
                    try:
                        calendar_days = driver.find_elements(By.CSS_SELECTOR, ".ui-datepicker-calendar td, .calendar-day, .day")
                        if calendar_days:
                            # Click a date in the middle of the month
                            middle_day = calendar_days[len(calendar_days) // 2]
                            middle_day.click()
                    except:
                        logger.warning("Could not interact with date picker calendar")
                
            elif element_type == "dropdowns":
                try:
                    # Better scroll to ensure element is visible
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", element)
                    time.sleep(0.5)  # Wait longer to ensure element is ready
                    
                    # Try JavaScript click first
                    try:
                        driver.execute_script("arguments[0].click();", element)
                        time.sleep(0.8)
                    except:
                        # Fall back to regular click
                        element.click()
                        time.sleep(0.8)
                    
                    # Try to find dropdown options
                    try:
                        # Look harder for options with multiple selector approaches
                        selectors = ["option", ".dropdown-item", ".select-option", 
                                    "li:not(.disabled)", "[role='option']"]
                        options = []
                        for selector in selectors:
                            options.extend(driver.find_elements(By.CSS_SELECTOR, selector))
                            
                        if options and len(options) > 1:
                            # Try JavaScript click on the option
                            driver.execute_script("arguments[0].click();", options[1])
                            return True
                        else:
                            # Try keyboard if no options found
                            element.send_keys(Keys.DOWN)
                            element.send_keys(Keys.ENTER)
                            return True
                    except:
                        logger.warning("Could not select dropdown option")
                        return False
                except Exception as e:
                    logger.error(f"Error interacting with dropdown: {e}")
                    return False
                
            elif element_type == "scrollable":
                # For scrollable elements, scroll down
                driver.execute_script("""
                    arguments[0].scrollTop = arguments[0].scrollHeight / 2;
                    // Mark the element to show scrolling happened
                    arguments[0].setAttribute('data-scrolled', 'true');
                """, element)

            elif element_type == "buttons":
                try:
                    # Better scroll with pause to ensure element is fully visible
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center', behavior: 'smooth'});", element)
                    time.sleep(1)  # Longer wait to ensure element is ready
                    
                    # First try: Check if button is enabled
                    is_enabled = driver.execute_script("return !arguments[0].disabled && !arguments[0].classList.contains('disabled');", element)
                    
                    if not is_enabled: try:
            if element_type == "date_pickers":
                # For date pickers, click and try to enter a date
                element.click()
                time.sleep(1)
                try:
                    element.send_keys("2023-06-15")
                except:
                    # Some date pickers open a calendar dialog instead
                    # Try to click a date in the dialog if it appears
                    try:
                        calendar_days = driver.find_elements(By.CSS_SELECTOR, ".ui-datepicker-calendar td, .calendar-day, .day")
                        if calendar_days:
                            # Click a date in the middle of the month
                            middle_day = calendar_days[len(calendar_days) // 2]
                            middle_day.click()
                    except:
                        logger.warning("Could not interact with date picker calendar")
                
            elif element_type == "dropdowns":
                try:
                    # Better scroll to ensure element is visible
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", element)
                    time.sleep(0.5)  # Wait longer to ensure element is ready
                    
                    # Try JavaScript click first
                    try:
                        driver.execute_script("arguments[0].click();", element)
                        time.sleep(0.8)
                    except:
                        # Fall back to regular click
                        element.click()
                        time.sleep(0.8)
                    
                    # Try to find dropdown options
                    try:
                        # Look harder for options with multiple selector approaches
                        selectors = ["option", ".dropdown-item", ".select-option", 
                                    "li:not(.disabled)", "[role='option']"]
                        options = []
                        for selector in selectors:
                            options.extend(driver.find_elements(By.CSS_SELECTOR, selector))
                            
                        if options and len(options) > 1:
                            # Try JavaScript click on the option
                            driver.execute_script("arguments[0].click();", options[1])
                            return True
                        else:
                            # Try keyboard if no options found
                            element.send_keys(Keys.DOWN)
                            element.send_keys(Keys.ENTER)
                            try:
                                # Last resort: regular click
                                element.click()
                                return True
                            except Exception as click_error:
                                logger.error(f"All click methods failed: {click_error}")
                                return False
                except Exception as e:
                    logger.error(f"Error clicking button: {e}")
                    return False

            elif element_type == "text_inputs":
                try:
                    # Better scroll with margin to ensure element is fully visible
                    driver.execute_script("""
                        arguments[0].scrollIntoView({block: 'center', inline: 'center'});
                        // Add some extra space to avoid headers/fixed elements
                        window.scrollBy(0, -100);
                    """, element)
                    time.sleep(1)  # Longer wait to ensure element is ready
                    
                    # Check if input is actually editable
                    is_editable = driver.execute_script("""
                        return !arguments[0].readOnly && 
                            !arguments[0].disabled && 
                            window.getComputedStyle(arguments[0]).opacity !== '0' &&
                            window.getComputedStyle(arguments[0]).visibility !== 'hidden';
                    """, element)
                    
                    if not is_editable:
                        logger.warning("Text input appears to be read-only or disabled")
                        # Still try to interact anyway
                    
                    # Try multiple interaction methods in sequence
                    try:
                        # Try JavaScript focus first
                        driver.execute_script("arguments[0].focus();", element)
                        time.sleep(0.5)
                        
                        # Try clearing using JavaScript
                        driver.execute_script("arguments[0].value = '';", element)
                        time.sleep(0.5)
                        
                        # Try sending keys using ActionChains
                        ActionChains(driver).move_to_element(element).click().send_keys("Test input text via KollabRT").perform()
                        return True
                    except Exception as js_error:
                        try:
                            # Fall back to standard Selenium methods
                            element.click()
                            element.clear()
                            element.send_keys("Test input text via KollabRT")
                            return True
                        except Exception as selenium_error:
                            logger.error(f"Both interaction methods failed: {selenium_error}")
                            return False
                except Exception as e:
                    logger.error(f"Error interacting with text input: {e}")
                    return False
                
            elif element_type == "checkboxes" or element_type == "radio_buttons":
                # For checkboxes and radio buttons, just click
                element.click()
                
            elif element_type == "hover_elements":
                # For hover elements, move to the element
                ActionChains(driver).move_to_element(element).perform()
                time.sleep(1)  # Wait for hover effect
                
            elif element_type == "modals":
                # For modals, click to open
                element.click()
                time.sleep(1)
                
                # Try to interact with modal content
                try:
                    modal_content = driver.find_elements(By.CSS_SELECTOR, ".modal-content, .dialog-content")
                    if modal_content:
                        # Click somewhere in the modal
                        ActionChains(driver).move_to_element(modal_content[0]).click().perform()
                except:
                    pass
                
            elif element_type == "responsive_elements":
                # For responsive elements, just click
                element.click()
                
            else:
                # Default interaction is to click
                element.click()
                
        except Exception as e:
            logger.error(f"Error interacting with {element_type} element: {e}")
    
    def _generate_report(self):
        """
        Generate a detailed HTML report
        """
        # Add summary statistics
        self.report["summary"] = {
            "total_issues": len(self.report["issues"]),
            "issues_by_type": {}
        }
        
        # Count issues by type
        for issue in self.report["issues"]:
            issue_type = issue["type"]
            if issue_type not in self.report["summary"]["issues_by_type"]:
                self.report["summary"]["issues_by_type"][issue_type] = 0
            self.report["summary"]["issues_by_type"][issue_type] += 1
        
        # Generate JSON report
        report_file = os.path.join(self.output_dir, f"kollabrt_report_{self.timestamp}.json")
        with open(report_file, 'w') as f:
            json.dump(self.report, f, indent=2)
        
        # Generate HTML report
        self._generate_html_report()
        
        logger.info(f"Report generated: {report_file}")
        
        return self.report, report_file
    
    def _generate_html_report(self):
        """
        Generate an HTML report with the test results
        """
        html_file = os.path.join(self.output_dir, f"kollabrt_report_{self.timestamp}.html")
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>KollabRT Screen Sharing Compatibility Report</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; line-height: 1.6; }}
                h1, h2, h3 {{ color: #2c3e50; }}
                .header {{ background-color: #3498db; color: white; padding: 20px; margin-bottom: 20px; border-radius: 5px; }}
                .summary {{ background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .device-info {{ background-color: #e8f4fd; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .issue {{ border: 1px solid #ddd; padding: 15px; margin-bottom: 15px; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                .issue:hover {{ box-shadow: 0 4px 8px rgba(0,0,0,0.2); }}
                .issue-header {{ display: flex; justify-content: space-between; align-items: center; }}
                .issue-type {{ font-weight: bold; color: #3498db; }}
                .issue-details {{ margin-top: 10px; }}
                .screenshot-container {{ display: flex; flex-direction: column; margin-top: 10px; }}
                .screenshot {{ max-width: 100%; height: auto; margin-top: 10px; border: 1px solid #ddd; }}
                .recommendations {{ background-color: #e8f5e9; padding: 15px; border-radius: 5px; margin-top: 20px; }}
                .fixes {{ background-color: #fff3e0; padding: 15px; border-radius: 5px; margin-top: 20px; }}
                .code-block {{ background-color: #f7f7f7; padding: 15px; border-radius: 5px; overflow-x: auto; font-family: monospace; margin: 10px 0; }}
                .footer {{ text-align: center; margin-top: 30px; font-size: 0.9em; color: #7f8c8d; }}
                @media (max-width: 768px) {{
                    .screenshot-container {{ flex-direction: column; }}
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>KollabRT Screen Sharing Compatibility Report</h1>
                <p>Test results for website shared through KollabRT</p>
            </div>
            
            <div class="device-info">
                <h2>Test Information</h2>
                <p><strong>Website:</strong> {self.report["url"]}</p>
                <p><strong>Timestamp:</strong> {self.report["timestamp"]}</p>
                <p><strong>Remote Device Type:</strong> {self.report["remote_device_type"]}</p>
            </div>
            
            <div class="summary">
                <h2>Summary</h2>
                <p><strong>Total issues examined:</strong> {self.report["summary"]["total_issues"]}</p>
                
                <h3>Issues by Type</h3>
                <ul>
        """
        
        for issue_type, count in self.report["summary"]["issues_by_type"].items():
            html_content += f"<li><strong>{issue_type}:</strong> {count}</li>"
        
        html_content += """
                </ul>
            </div>
            
            <h2>Detected Issues</h2>
        """
        
        # Add each issue
        for i, issue in enumerate(self.report["issues"]):
            html_content += f"""
            <div class="issue">
                <div class="issue-header">
                    <span class="issue-type">Issue #{i+1}: {issue["type"]}</span>
                </div>
                <div class="issue-details">
                    <p>{issue["description"]}</p>
            """
            
            # Add screenshots if available
            if "screenshots" in issue:
                for screenshot_type, screenshot_path in issue["screenshots"].items():
                    if screenshot_path:
                        try:
                            rel_path = os.path.relpath(screenshot_path, self.output_dir)
                            html_content += f"""
                                <div class="screenshot-container">
                                    <h4>{screenshot_type.replace('_', ' ').title()}</h4>
                                    <img class="screenshot" src="{rel_path}" alt="{screenshot_type}">
                                </div>
                            """
                        except:
                            # In case the path can't be resolved
                            pass
            
            html_content += """
                </div>
            </div>
            """
        
        # Add recommendations based on device type
        html_content += """
            <div class="recommendations">
                <h2>Recommendations for KollabRT Screen Sharing</h2>
        """
        
        if self.device_type == "mobile":
            html_content += """
                <h3>Mobile-Specific Recommendations</h3>
                <ul>
                    <li><strong>Touch targets:</strong> Ensure touch targets are at least 44x44 pixels and have sufficient spacing.</li>
                    <li><strong>Virtual keyboard:</strong> Test with virtual keyboard open to ensure layout doesn't break.</li>
                    <li><strong>Fixed positioning:</strong> Be cautious with fixed positioning as it can cause issues when the virtual keyboard opens.</li>
                    <li><strong>Hover states:</strong> Replace hover interactions with click/tap events for mobile users.</li>
                    <li><strong>Native form controls:</strong> Consider using polyfills for consistent date picker, dropdown rendering across devices.</li>
                    <li><strong>Meta viewport tag:</strong> Ensure your page includes <code>&lt;meta name="viewport" content="width=device-width, initial-scale=1"&gt;</code>.</li>
                    <li><strong>Screen sharing fixes:</strong> Add <code>transform: translateZ(0);</code> to important elements to force hardware acceleration.</li>
                    <li><strong>Z-index issues:</strong> Use higher z-index values (1000+) for dropdowns and popovers in screen sharing context.</li>
                </ul>
"""
        elif self.device_type == "tablet":
            html_content += """
                <h3>Tablet-Specific Recommendations</h3>
                <ul>
                    <li><strong>Orientation changes:</strong> Test in both portrait and landscape orientations during screen sharing.</li>
                    <li><strong>Input handling:</strong> Ensure both touch and mouse/keyboard inputs work correctly.</li>
                    <li><strong>Responsive design:</strong> Verify that tablet-specific layouts render correctly when shared.</li>
                    <li><strong>Split views:</strong> Test with the browser in split-screen mode if applicable.</li>
                    <li><strong>Form elements:</strong> Ensure custom form controls work properly with both touch and keyboard.</li>
                    <li><strong>Screen sharing optimization:</strong> Add <code>will-change: transform;</code> to problematic elements.</li>
                </ul>
"""
        else:  # desktop
            html_content += """
                <h3>General Screen Sharing Recommendations</h3>
                <ul>
                    <li><strong>Hardware acceleration:</strong> Use CSS techniques to force hardware acceleration where needed.</li>
                    <li><strong>Z-index management:</strong> Implement a z-index strategy to ensure elements appear correctly.</li>
                    <li><strong>Event bubbling:</strong> Ensure events are properly captured and don't get lost in the sharing process.</li>
                    <li><strong>Focus states:</strong> Make sure focus indicators are clearly visible in the shared view.</li>
                    <li><strong>Animation performance:</strong> Optimize or reduce animations that cause issues in shared views.</li>
                </ul>
"""
        
        html_content += """
                <h3>CSS Fixes for Common KollabRT Screen Sharing Issues</h3>
             <div class="code-block">
/* Force hardware acceleration for important elements */
.important-ui-element {
    transform: translateZ(0);
    will-change: transform;
    -webkit-backface-visibility: hidden;
}

/* Ensure dropdowns appear above other elements */
.dropdown, .select-menu, .datepicker {
    z-index: 9999 !important;
    position: relative;
}

/* Fix scrollable areas */
.scrollable-content {
    overflow: auto !important;
    -webkit-overflow-scrolling: touch;
    transform: translateZ(0);
}

/* Ensure elements receive click events */
button, select, input, .interactive-element {
    pointer-events: auto !important;
}

/* Fix fixed position elements */
.fixed-element, .sticky-header {
    position: fixed !important;
    transform: translateZ(0);
    z-index: 1000;
}
                </div>
                
                <h3>JavaScript Fixes for KollabRT Screen Sharing</h3>
                <div class="code-block">
// Script to inject into your application to fix common screen sharing issues
(function() {
    // Fix z-index issues with dropdowns and modals
    document.querySelectorAll('.dropdown-menu, .modal, .popover, .tooltip').forEach(function(elem) {
        elem.style.zIndex = '9999';
    });
    
    // Fix scrollable areas
    document.querySelectorAll('.scroll, .overflow-auto, [style*="overflow"]').forEach(function(elem) {
        elem.style.overflow = 'auto';
        elem.style.webkitOverflowScrolling = 'touch';
        elem.style.transform = 'translateZ(0)';
    });
    
    // Ensure click events propagate correctly
    document.querySelectorAll('button, a, select, input, [role="button"]').forEach(function(elem) {
        elem.style.pointerEvents = 'auto';
        
        // Add redundant click handler
        elem.addEventListener('click', function(e) {
            // This helps ensure the click is recognized
            e.stopPropagation();
        }, true);
    });
    
    // Create a MutationObserver to apply fixes to dynamically added elements
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                mutation.addedNodes.forEach(function(node) {
                    // Apply fixes to newly added elements
                    if (node.querySelectorAll) {
                        node.querySelectorAll('.dropdown-menu, .modal, .scroll, button, a, select, input')
                            .forEach(function(elem) {
                                elem.style.zIndex = '9999';
                                elem.style.pointerEvents = 'auto';
                            });
                    }
                });
            }
        });
    });
    
    // Start observing the document
    observer.observe(document.body, { 
        childList: true,
        subtree: true
    });
    
    console.log('KollabRT compatibility fixes applied');
})();
                </div>
            </div>
            
            <div class="footer">
                <p>KollabRT Screen Sharing Compatibility Test | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            </div>
        </body>
        </html>
        """
        
        with open(html_file, 'w') as f:
            f.write(html_content)
        
        logger.info(f"HTML report generated: {html_file}")
        return html_file

    def installExtension(self):
        # Path to your unpacked extension directory (without manifest.json)
        extension_path = '/home/admin1/Documents/mk/KollabRT Extension UniqueId 34/KollabRT Extension UniqueId'

        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument(f'load-extension=/home/admin1/Documents/mk/KollabRT Extension UniqueId 34/KollabRT Extension UniqueId')

        # Initialize WebDriver with ChromeDriverManager
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # Maximize window
        driver.maximize_window()

        # Wait for the popup to load
        return driver

def main():
    """
    Main function to run the KollabRT compatibility tester
    """
    parser = argparse.ArgumentParser(
        description="Test UI compatibility for websites shared through KollabRT Chrome extension",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic test with default KollabRT login
  python kollabrt_compatibility_tester.py -u https://www.farmers.com -d mobile
  
  # Test with custom invite emails
  python kollabrt_compatibility_tester.py -u https://www.farmers.com -d tablet --invite user1@example.com user2@example.com
        """
    )
    
    parser.add_argument("-u", "--url", required=True, help="URL of the website to test")
    parser.add_argument("-d", "--device", choices=["mobile", "tablet", "desktop"], 
                      default="mobile", help="Type of remote device (default: mobile)")
    parser.add_argument("--invite", nargs="+", metavar="EMAIL", 
                      help="Email addresses to invite to the screen sharing session")
    parser.add_argument("-o", "--output-dir", default="test_results", 
                      help="Directory to store test results (default: test_results)")
    parser.add_argument("--extension-path", help="Path to KollabRT extension .crx file (optional)")
    parser.add_argument("--open-report", action="store_true", 
                      help="Open the HTML report in a browser when testing is complete")
    
    args = parser.parse_args()
    
    print("========================")
    print("KollabRT Screen Sharing Compatibility Tester")
    print("========================")
    print(f"Testing URL: {args.url}")
    print(f"Remote Device Type: {args.device}")
    if args.invite:
        print(f"Inviting: {', '.join(args.invite)}")
    print(f"Output Directory: {args.output_dir}")
    print("========================")
    print("\nFollow the interactive prompts to set up KollabRT and test elements.\n")
    
    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Initialize and run the tester
    tester = KollabRTCompatibilityTester(
        website_url=args.url,
        invite_emails=args.invite,
        remote_device_type=args.device,
        output_dir=args.output_dir,
        extension_path=args.extension_path
    )
    
    report, report_file = tester.run_test()
    
    if report:
        # Print summary
        print("\n===== Testing Complete =====")
        print(f"URL: {report['url']}")
        print(f"Total issues examined: {report['summary']['total_issues']}")
        
        print("\nIssues by type:")
        for issue_type, count in report['summary']['issues_by_type'].items():
            print(f"  {issue_type}: {count}")
        
        # Find the HTML report
        html_files = [f for f in os.listdir(args.output_dir) 
                    if f.startswith("kollabrt_report_") and f.endswith(".html")]
        
        if html_files:
            report_path = os.path.join(args.output_dir, html_files[0])
            print(f"\nDetailed report saved to: {report_path}")
            
            if args.open_report:
                import webbrowser
                print("Opening report in browser...")
                webbrowser.open(f"file://{os.path.abspath(report_path)}")
        
        print("\nRecommendations:")
        print("1. Review the HTML report for detailed information on each issue")
        print("2. Apply the suggested CSS and JavaScript fixes to your web application")
        print("3. Implement device-specific adjustments for optimal compatibility with KollabRT")
        
    else:
        print("\n===== Testing Failed =====")
        print("Could not complete the testing process. Check the logs for more information.")
    
    return 0

 

if __name__ == "__main__":
    main()