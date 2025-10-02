import requests
import sys
import json
from datetime import datetime, timezone

class QuickMeetupsAPITester:
    def __init__(self, base_url="https://quick-meetups.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.cart_items = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
        
        result = {
            "test_name": name,
            "status": "PASS" if success else "FAIL",
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        print(f"{status} - {name}: {details}")
        return success

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}, Expected: {expected_status}"
            
            if success:
                try:
                    response_data = response.json()
                    return self.log_test(name, True, details), response_data
                except:
                    return self.log_test(name, True, details), {}
            else:
                try:
                    error_data = response.json()
                    details += f", Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details += f", Response: {response.text[:100]}"
                return self.log_test(name, False, details), {}

        except requests.exceptions.RequestException as e:
            return self.log_test(name, False, f"Request failed: {str(e)}"), {}

    def test_root_endpoint(self):
        """Test API root endpoint"""
        success, data = self.run_test("API Root", "GET", "", 200)
        return success

    def test_user_registration(self):
        """Test user registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        user_data = {
            "email": f"test_user_{timestamp}@example.com",
            "username": f"testuser_{timestamp}",
            "password": "TestPass123!"
        }
        
        success, data = self.run_test("User Registration", "POST", "auth/register", 200, user_data)
        if success and 'id' in data:
            self.user_id = data['id']
        return success

    def test_user_login(self):
        """Test user login"""
        timestamp = datetime.now().strftime('%H%M%S')
        login_data = {
            "email": f"test_user_{timestamp}@example.com",
            "password": "TestPass123!"
        }
        
        success, data = self.run_test("User Login", "POST", "auth/login", 200, login_data)
        if success and 'access_token' in data:
            self.token = data['access_token']
            return True
        return False

    def test_get_current_user(self):
        """Test get current user info"""
        if not self.token:
            return self.log_test("Get Current User", False, "No token available")
        
        success, data = self.run_test("Get Current User", "GET", "auth/me", 200)
        return success

    def test_create_sample_data(self):
        """Test sample data creation"""
        success, data = self.run_test("Create Sample Data", "POST", "sample-data", 200)
        return success

    def test_get_products(self):
        """Test get products endpoint"""
        success, data = self.run_test("Get Products", "GET", "products", 200)
        if success and isinstance(data, list) and len(data) > 0:
            return self.log_test("Products Data Validation", True, f"Found {len(data)} products")
        elif success:
            return self.log_test("Products Data Validation", False, "No products found")
        return False

    def test_get_events(self):
        """Test get events endpoint"""
        success, data = self.run_test("Get Events", "GET", "events", 200)
        if success and isinstance(data, list) and len(data) > 0:
            return self.log_test("Events Data Validation", True, f"Found {len(data)} events")
        elif success:
            return self.log_test("Events Data Validation", False, "No events found")
        return False

    def test_add_product_to_cart(self):
        """Test adding product to cart"""
        if not self.token:
            return self.log_test("Add Product to Cart", False, "No token available")
        
        # First get a product
        success, products = self.run_test("Get Products for Cart", "GET", "products", 200)
        if not success or not products:
            return self.log_test("Add Product to Cart", False, "No products available")
        
        product_id = products[0]['id']
        cart_data = {
            "product_id": product_id,
            "item_type": "product",
            "quantity": 1
        }
        
        success, data = self.run_test("Add Product to Cart", "POST", "cart/add", 200, cart_data)
        return success

    def test_add_event_to_cart(self):
        """Test adding event to cart"""
        if not self.token:
            return self.log_test("Add Event to Cart", False, "No token available")
        
        # First get an event
        success, events = self.run_test("Get Events for Cart", "GET", "events", 200)
        if not success or not events:
            return self.log_test("Add Event to Cart", False, "No events available")
        
        event_id = events[0]['id']
        cart_data = {
            "event_id": event_id,
            "item_type": "event",
            "quantity": 1
        }
        
        success, data = self.run_test("Add Event to Cart", "POST", "cart/add", 200, cart_data)
        return success

    def test_get_cart(self):
        """Test get cart items"""
        if not self.token:
            return self.log_test("Get Cart", False, "No token available")
        
        success, data = self.run_test("Get Cart", "GET", "cart", 200)
        if success and isinstance(data, list):
            self.cart_items = data
            return self.log_test("Cart Data Validation", True, f"Found {len(data)} cart items")
        return False

    def test_create_checkout_session(self):
        """Test checkout session creation"""
        if not self.token or not self.cart_items:
            return self.log_test("Create Checkout Session", False, "No token or cart items available")
        
        checkout_data = {
            "cart_items": [item['id'] for item in self.cart_items],
            "success_url": f"{self.base_url}/success",
            "cancel_url": self.base_url
        }
        
        success, data = self.run_test("Create Checkout Session", "POST", "checkout/session", 200, checkout_data)
        if success and 'url' in data and 'session_id' in data:
            return self.log_test("Checkout Session Validation", True, f"Session created with ID: {data.get('session_id', 'N/A')}")
        return False

    def test_remove_cart_item(self):
        """Test removing item from cart"""
        if not self.token or not self.cart_items:
            return self.log_test("Remove Cart Item", False, "No token or cart items available")
        
        item_id = self.cart_items[0]['id']
        success, data = self.run_test("Remove Cart Item", "DELETE", f"cart/{item_id}", 200)
        return success

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting QuickMeetups API Testing...")
        print(f"📍 Testing API at: {self.api_url}")
        print("=" * 60)

        # Test sequence
        tests = [
            ("API Root", self.test_root_endpoint),
            ("User Registration", self.test_user_registration),
            ("User Login", self.test_user_login),
            ("Get Current User", self.test_get_current_user),
            ("Create Sample Data", self.test_create_sample_data),
            ("Get Products", self.test_get_products),
            ("Get Events", self.test_get_events),
            ("Add Product to Cart", self.test_add_product_to_cart),
            ("Add Event to Cart", self.test_add_event_to_cart),
            ("Get Cart", self.test_get_cart),
            ("Create Checkout Session", self.test_create_checkout_session),
            ("Remove Cart Item", self.test_remove_cart_item),
        ]

        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                test_func()
            except Exception as e:
                self.log_test(test_name, False, f"Exception: {str(e)}")

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        if success_rate < 70:
            print("⚠️  WARNING: Low success rate - major issues detected")
        elif success_rate < 90:
            print("⚠️  Some issues detected - review failed tests")
        else:
            print("✅ Excellent! Most tests passed")

        return self.tests_passed == self.tests_run

def main():
    tester = QuickMeetupsAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    with open('/app/test_reports/backend_api_results.json', 'w') as f:
        json.dump({
            'summary': {
                'total_tests': tester.tests_run,
                'passed_tests': tester.tests_passed,
                'success_rate': (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0,
                'timestamp': datetime.now().isoformat()
            },
            'test_results': tester.test_results
        }, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())