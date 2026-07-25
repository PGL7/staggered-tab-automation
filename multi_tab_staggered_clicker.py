import asyncio
from playwright.async_api import async_playwright
from datetime import datetime, timedelta

# ==========================================
# CONFIGURATION - CHANGE THESE VALUES
# ==========================================
# Optional: choose a preset to quickly match your intention.
# Set to None to use manual values below.
# Available presets: "generic_form", "slot_booking", "checkout_step"
USE_PRESET = "generic_form"

# Describe your automation goal (used in logs only).
INTENT_LABEL = "Timed multi-tab action"

# Put your login/portal/start page here.
# The script captures the exact final URL after manual navigation.
START_URL = "https://example.com/login"

# --- BUTTON SETTINGS ---
# "text" is the most reliable because UI classes change, but button labels rarely do.
LOCATOR_TYPE = "text" 
BUTTON_IDENTIFIER = "Submit"

# Add one or more success texts. If any appears, the script pauses that tab for takeover.
# Leave empty [] to disable success detection.
SUCCESS_TEXTS = [
    "Success",
    "Completed"
]

# --- HIGH-PRECISION STAGGER SETTINGS ---
# 20 tabs at 0.5-second intervals = exactly 10-second sweep window!
NUM_TABS = 28                       
INTERVAL_SECONDS =0.25             

# The base start time of your sweep (24-hour format: HH:MM:SS)
# Set to 14:59:57 to cover the window up to 15:00:07
START_TIME_STR = "14:59:55"        

# Set to True to block images/CSS for speed. 
# SET TO FALSE if pages load blank, as modern frameworks (Vue/Quasar) need CSS to render.
BLOCK_ASSETS = False               

# Set to False so you can see the browser to log in!
HEADLESS_MODE = False               

# Intention presets. You can extend this dictionary with your own flows.
PRESETS = {
    "generic_form": {
        "intent_label": "Generic form submission",
        "start_url": "https://example.com/login",
        "locator_type": "text",
        "button_identifier": "Submit",
        "success_texts": ["Success", "Completed"],
    },
    "slot_booking": {
        "intent_label": "Time slot booking",
        "start_url": "https://example.com/booking",
        "locator_type": "text",
        "button_identifier": "Book now",
        "success_texts": ["Booking confirmed", "Reservation successful"],
    },
    "checkout_step": {
        "intent_label": "Checkout step confirmation",
        "start_url": "https://example.com/checkout",
        "locator_type": "text",
        "button_identifier": "Place order",
        "success_texts": ["Order confirmed", "Thank you"],
    },
}

if USE_PRESET is not None:
    preset = PRESETS.get(USE_PRESET)
    if preset is None:
        available = ", ".join(PRESETS.keys())
        raise ValueError(f"Invalid USE_PRESET: {USE_PRESET}. Available presets: {available}")

    INTENT_LABEL = preset.get("intent_label", INTENT_LABEL)
    START_URL = preset.get("start_url", START_URL)
    LOCATOR_TYPE = preset.get("locator_type", LOCATOR_TYPE)
    BUTTON_IDENTIFIER = preset.get("button_identifier", BUTTON_IDENTIFIER)
    SUCCESS_TEXTS = preset.get("success_texts", SUCCESS_TEXTS)

# ==========================================

async def setup_tab_and_wait(context, tab_id, target_time, actual_target_url):
    """
    Opens a tab, loads the page, waits for its specific assigned millisecond, and clicks.
    """
    page = await context.new_page()
    
    # Optional speed optimization
    if BLOCK_ASSETS:
        await page.route("**/*", lambda route: route.abort() 
                     if route.request.resource_type in ["image", "stylesheet", "media", "font"] 
                     else route.continue_())

    print(f"[Tab {tab_id:02d}] Navigating to captured URL...")
    try:
        # Navigate to the exact URL captured during the manual setup step
        await page.goto(actual_target_url, wait_until="domcontentloaded")
        
        # Decide how to find the button based on LOCATOR_TYPE
        if LOCATOR_TYPE == "text":
            button_locator = page.get_by_role("button", name=BUTTON_IDENTIFIER).first
        elif LOCATOR_TYPE == "css":
            button_locator = page.locator(BUTTON_IDENTIFIER).first
        elif LOCATOR_TYPE == "xpath":
            button_locator = page.locator(BUTTON_IDENTIFIER).first
        else:
            print(f"[Tab {tab_id:02d}] Invalid LOCATOR_TYPE. Please use 'text', 'css', or 'xpath'.")
            return
            
        # Ensure the button exists before we wait for the target time
        await button_locator.wait_for(state="visible", timeout=20000)
        print(f"[Tab {tab_id:02d}] Page loaded. Target time assigned: {target_time.strftime('%H:%M:%S.%f')[:-3]}")
    except Exception as e:
        print(f"[Tab {tab_id:02d}] Error loading page or finding button: {e}")
        return

    # --- HIGH-PRECISION SCHEDULING ---
    # 1. Coarse Wait: Use standard sleep to wait until 0.2 seconds before the target
    now = datetime.now()
    coarse_wait_seconds = (target_time - now).total_seconds() - 0.2

    if coarse_wait_seconds > 0:
        await asyncio.sleep(coarse_wait_seconds)
    
    # 2. Fine Wait (Non-blocking Yielding Loop):
    # This keeps checking the time in microsecond intervals, yielding control back to the 
    # event loop so other tabs can fire at their respective times.
    while datetime.now() < target_time:
        await asyncio.sleep(0.001)  # Yield for 1 millisecond
    
    # CLICK THE BUTTON AT THE EXACT ASSIGNED MOMENT
    try:
        click_time = datetime.now()
        print(f"[Tab {tab_id:02d}] CLICKING NOW. Actual: {click_time.strftime('%H:%M:%S.%f')[:-3]} (Target Offset: +{(tab_id-1)*INTERVAL_SECONDS:.1f}s)")
        await button_locator.click()
        
        # Check whether the click produced the expected success state
        try:
            if SUCCESS_TEXTS:
                # Create a combined locator that looks for ANY success text
                success_locator = page.get_by_text(SUCCESS_TEXTS[0])
                for text in SUCCESS_TEXTS[1:]:
                    success_locator = success_locator.or_(page.get_by_text(text))

                # Wait up to 10 seconds for any success text to appear
                await success_locator.first.wait_for(state="visible", timeout=10000)
                print(f"\n[Tab {tab_id:02d}] SUCCESS DETECTED at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}. Pausing so you can take over.")
                print("Bringing this tab to the front. The script will wait here.\n")

                # Automatically switch to this tab so you can see it immediately
                await page.bring_to_front()

                # page.pause() stops the Python script here but keeps the browser active
                await page.pause()
            else:
                print(f"[Tab {tab_id:02d}] Success detection skipped (SUCCESS_TEXTS is empty).")
        except Exception:
            # We don't close the tab here if it fails; we just let it finish.
            # All completed tabs are kept open at the end of the script!
            print(f"[Tab {tab_id:02d}] Normal/unsuccessful result.")

        # Keep the tab open for a few seconds to let the action process
        await asyncio.sleep(5)
        print(f"[Tab {tab_id:02d}] Action completed.")
    except Exception as e:
        print(f"[Tab {tab_id:02d}] Error clicking button: {e}")

async def main():
    # Parse the start time for today
    now = datetime.now()
    start_time_obj = datetime.strptime(START_TIME_STR, "%H:%M:%S").time()
    base_start_datetime = datetime.combine(now.date(), start_time_obj)

    # If the time has already passed today, assume it's for tomorrow
    if base_start_datetime < now:
         base_start_datetime += timedelta(days=1)
         print(f"Target start time already passed today. Setting for tomorrow at {START_TIME_STR}")

    # Build the precise timetable for the timed action
    print("\n" + "="*50)
    print(f"TIMETABLE FOR: {INTENT_LABEL}")
    print("="*50)
    for i in range(NUM_TABS):
        tab_target = base_start_datetime + timedelta(seconds=i * INTERVAL_SECONDS)
        print(f"  Tab {i+1:02d}: Target Click -> {tab_target.strftime('%H:%M:%S.%f')[:-3]}")
    print("="*50 + "\n")

    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=HEADLESS_MODE)
        
        # Create a single context. All tabs inside this context share cookies!
        context = await browser.new_context()

        # ==========================================
        # MANUAL LOGIN STEP
        # ==========================================
        print("[Setup] Opening a browser window for login...")
        login_page = await context.new_page()
        await login_page.goto(START_URL)
        
        print("\nPlease log in using the open browser window.")
        print(f"IMPORTANT: Navigate to the page that has the target button: '{BUTTON_IDENTIFIER}'.")
        print("Do not click the button yet. Leave the page open on that screen.")
        print("When ready, come back to this terminal window.")
        
        # Pauses the script in the terminal until the user presses Enter
        await asyncio.to_thread(input, "\nPRESS ENTER IN THE TERMINAL TO START THE TIMED SWEEP... ") 
        
        # Capture the actual active URL we landed on after logging in!
        actual_target_url = login_page.url
        print(f"\n[Setup] Captured authenticated URL: {actual_target_url}")
        print(f"[Setup] Starting {NUM_TABS} concurrent tabs, scheduled at {INTERVAL_SECONDS}s offsets...")
        print("="*50 + "\n")
        
        # Close the setup/manual login tab to keep things clean
        await login_page.close()
        # ==========================================

        # Create tasks for all tabs, calculating the staggered targets dynamically
        tasks = []
        for i in range(NUM_TABS):
            tab_target_time = base_start_datetime + timedelta(seconds=i * INTERVAL_SECONDS)
            tasks.append(setup_tab_and_wait(context, i + 1, tab_target_time, actual_target_url))

        # Run all tabs concurrently
        await asyncio.gather(*tasks)

        # ==========================================
        # MANUAL OVERRIDE PAUSE
        # ==========================================
        # Keep browser/tabs open so you can manually inspect results.
        print("\n" + "="*50)
        print("TIMED SWEEP COMPLETE.")
        print("All tabs have completed their clicking attempts.")
        print("The browser and all tabs remain open for manual inspection.")
        print("When finished, press ENTER in the terminal to close all windows.")
        print("="*50 + "\n")
        
        await asyncio.to_thread(input, "Press Enter to close all browser tabs and exit... ")

        # Cleanup
        await context.close()
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
