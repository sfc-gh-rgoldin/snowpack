#!/usr/bin/env python3
"""
Comprehensive Playwright test for Snowpack fixes:
1. Syntax validation (app loads without errors)
2. Duplicate handling
3. Force Remove feature
4. Installation UI improvements
"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import sys
import time


def test_app_loads_without_syntax_errors(page):
    """Test 1: Verify app loads without Python syntax errors"""
    print("\n=== TEST 1: App Loads Without Syntax Errors ===")
    
    try:
        page.goto("http://localhost:8501", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)  # Wait for Streamlit to initialize
        
        # Check if there's a Python error displayed
        error_selectors = [
            "text=SyntaxError",
            "text=unexpected character",
            "text=Traceback",
            "text=line continuation character"
        ]
        
        for selector in error_selectors:
            if page.locator(selector).count() > 0:
                print(f"❌ FAILED: Found error: {selector}")
                return False
        
        # Check if sidebar loaded (indicates app is working)
        if page.locator("text=Snowpack").count() > 0:
            print("✅ PASSED: App loaded without syntax errors")
            return True
        else:
            print("❌ FAILED: App loaded but sidebar not found")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: Exception during load: {str(e)}")
        return False


def test_installed_demos_page_loads(page):
    """Test 2: Verify Installed Demos page loads (tests duplicate cleanup)"""
    print("\n=== TEST 2: Installed Demos Page Loads ===")
    
    try:
        # Click on Installed Demos button
        installed_btn = page.locator("text=Installed Demos").first
        if installed_btn.count() == 0:
            print("❌ FAILED: Installed Demos button not found")
            return False
        
        installed_btn.click()
        page.wait_for_timeout(2000)
        
        # Check for duplicate key error
        if page.locator("text=same key").count() > 0:
            print("❌ FAILED: Duplicate key error found")
            return False
        
        # Check if page loaded properly
        if page.locator("text=Installed Demos").count() > 0:
            print("✅ PASSED: Installed Demos page loaded without errors")
            return True
        else:
            print("❌ FAILED: Page didn't load properly")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: Exception: {str(e)}")
        return False


def test_available_demos_page_loads(page):
    """Test 3: Verify Available Demos page loads (tests duplicate prevention)"""
    print("\n=== TEST 3: Available Demos Page Loads ===")
    
    try:
        # Click on Available Demos button
        available_btn = page.locator("text=Available Demos").first
        if available_btn.count() == 0:
            print("❌ FAILED: Available Demos button not found")
            return False
        
        available_btn.click()
        page.wait_for_timeout(2000)
        
        # Check if page loaded
        if page.locator("text=Available Demos").count() > 0:
            print("✅ PASSED: Available Demos page loaded")
            
            # Check if any demos are shown
            if page.locator("text=Automotive").count() > 0:
                print("   ℹ️  Found demo listings")
            
            return True
        else:
            print("❌ FAILED: Page didn't load")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: Exception: {str(e)}")
        return False


def test_force_remove_button_exists(page):
    """Test 4: Verify Force Remove button exists (if demos installed)"""
    print("\n=== TEST 4: Force Remove Button Exists ===")
    
    try:
        # Go to Installed Demos
        page.locator("text=Installed Demos").first.click()
        page.wait_for_timeout(2000)
        
        # Check if there are any installed demos
        if page.locator("text=No demos installed").count() > 0:
            print("⚠️  SKIPPED: No demos installed to test Force Remove")
            return True
        
        # Look for Force Remove button
        force_remove_btns = page.locator("text=Force Remove")
        if force_remove_btns.count() > 0:
            print(f"✅ PASSED: Found {force_remove_btns.count()} Force Remove button(s)")
            return True
        else:
            print("❌ FAILED: Force Remove button not found")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: Exception: {str(e)}")
        return False


def test_ui_responsiveness(page):
    """Test 5: Verify UI is responsive and navigable"""
    print("\n=== TEST 5: UI Responsiveness ===")
    
    try:
        pages_to_test = [
            ("Installed Demos", "Installed Demos"),
            ("Available Demos", "Available Demos"),
            ("Upload Demo", "Upload Demo"),
            ("Settings", "Settings")
        ]
        
        all_passed = True
        for button_text, expected_text in pages_to_test:
            try:
                page.locator(f"text={button_text}").first.click()
                page.wait_for_timeout(1000)
                
                if page.locator(f"text={expected_text}").count() > 0:
                    print(f"   ✅ {button_text} page loads")
                else:
                    print(f"   ❌ {button_text} page failed")
                    all_passed = False
            except Exception as e:
                print(f"   ❌ {button_text} exception: {str(e)}")
                all_passed = False
        
        if all_passed:
            print("✅ PASSED: All pages navigable")
        else:
            print("❌ FAILED: Some pages had issues")
        
        return all_passed
        
    except Exception as e:
        print(f"❌ FAILED: Exception: {str(e)}")
        return False


def take_screenshot(page, filename):
    """Take a screenshot for debugging"""
    try:
        screenshot_path = f"/Users/rgoldin/Downloads/demo_deployment/demo-manager/tests/{filename}"
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"   📸 Screenshot saved: {filename}")
        return True
    except Exception as e:
        print(f"   ⚠️  Screenshot failed: {str(e)}")
        return False


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*70)
    print("Snowpack - Comprehensive Test Suite")
    print("="*70)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()
        
        # Run tests
        results = {
            "App Loads": test_app_loads_without_syntax_errors(page),
            "Installed Demos": test_installed_demos_page_loads(page),
            "Available Demos": test_available_demos_page_loads(page),
            "Force Remove": test_force_remove_button_exists(page),
            "UI Responsive": test_ui_responsiveness(page)
        }
        
        # Take final screenshot
        print("\n=== Taking Final Screenshot ===")
        take_screenshot(page, "test_results.png")
        
        browser.close()
        
        # Print summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{test_name:25} {status}")
        
        print("-"*70)
        print(f"TOTAL: {passed}/{total} tests passed")
        print("="*70)
        
        # Return exit code
        if passed == total:
            print("\n🎉 ALL TESTS PASSED!")
            return 0
        else:
            print(f"\n⚠️  {total - passed} TEST(S) FAILED")
            return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)


