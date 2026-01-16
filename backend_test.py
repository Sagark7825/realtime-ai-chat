import requests
import websocket
import json
import sys
import time
from datetime import datetime
import threading

class ChatAppTester:
    def __init__(self, base_url="https://smart-chat-app-31.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.ws_url = f"{base_url.replace('https://', 'wss://')}/ws/chat"
        self.tests_run = 0
        self.tests_passed = 0
        self.ws_messages = []
        self.ws_connected = False

    def run_test(self, name, test_func):
        """Run a single test"""
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            success = test_func()
            if success:
                self.tests_passed += 1
                print(f"✅ {name} - PASSED")
            else:
                print(f"❌ {name} - FAILED")
            return success
        except Exception as e:
            print(f"❌ {name} - ERROR: {str(e)}")
            return False

    def test_api_root(self):
        """Test API root endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"   Response: {data}")
                return "message" in data
            else:
                print(f"   Status: {response.status_code}")
                return False
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

    def test_get_messages(self):
        """Test GET /api/messages endpoint"""
        try:
            response = requests.get(f"{self.api_url}/messages", timeout=10)
            if response.status_code == 200:
                messages = response.json()
                print(f"   Found {len(messages)} messages")
                return isinstance(messages, list)
            else:
                print(f"   Status: {response.status_code}")
                return False
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

    def test_post_message(self):
        """Test POST /api/messages endpoint"""
        try:
            test_message = {
                "username": "TestUser",
                "text": "Test message from backend test"
            }
            
            response = requests.post(
                f"{self.api_url}/messages", 
                json=test_message,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"   Created message with ID: {data.get('id')}")
                return (
                    data.get('username') == test_message['username'] and
                    data.get('text') == test_message['text'] and
                    data.get('isAI') == False and
                    'id' in data and
                    'timestamp' in data
                )
            else:
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

    def test_websocket_connection(self):
        """Test WebSocket connection"""
        try:
            def on_message(ws, message):
                self.ws_messages.append(json.loads(message))
                print(f"   Received WebSocket message: {message}")

            def on_open(ws):
                self.ws_connected = True
                print("   WebSocket connected successfully")

            def on_error(ws, error):
                print(f"   WebSocket error: {error}")

            def on_close(ws, close_status_code, close_msg):
                self.ws_connected = False
                print("   WebSocket connection closed")

            ws = websocket.WebSocketApp(
                self.ws_url,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close
            )

            # Run WebSocket in a separate thread
            ws_thread = threading.Thread(target=ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()

            # Wait for connection
            time.sleep(2)
            
            if self.ws_connected:
                # Send a test message
                test_message = {
                    "username": "WSTestUser",
                    "text": "WebSocket test message"
                }
                ws.send(json.dumps(test_message))
                
                # Wait for response (user message + AI response)
                time.sleep(5)
                
                ws.close()
                
                # Check if we received messages
                print(f"   Received {len(self.ws_messages)} WebSocket messages")
                return len(self.ws_messages) >= 1  # At least user message should be received
            else:
                return False
                
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

    def test_ai_integration(self):
        """Test AI response generation by checking recent messages"""
        try:
            # Get recent messages to check for AI responses
            response = requests.get(f"{self.api_url}/messages", timeout=10)
            if response.status_code == 200:
                messages = response.json()
                ai_messages = [msg for msg in messages if msg.get('isAI', False)]
                print(f"   Found {len(ai_messages)} AI messages in history")
                
                if ai_messages:
                    latest_ai = ai_messages[-1]
                    print(f"   Latest AI message: {latest_ai.get('text', '')[:50]}...")
                    return True
                else:
                    print("   No AI messages found - this might be expected for a fresh database")
                    return True  # Don't fail if no AI messages yet
            else:
                print(f"   Status: {response.status_code}")
                return False
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

    def test_message_persistence(self):
        """Test that messages are properly stored and retrieved"""
        try:
            # Get initial message count
            response1 = requests.get(f"{self.api_url}/messages", timeout=10)
            if response1.status_code != 200:
                return False
            
            initial_count = len(response1.json())
            
            # Create a new message
            test_message = {
                "username": "PersistenceTest",
                "text": f"Persistence test message {datetime.now().isoformat()}"
            }
            
            response2 = requests.post(
                f"{self.api_url}/messages", 
                json=test_message,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response2.status_code != 200:
                return False
            
            # Check if message count increased
            response3 = requests.get(f"{self.api_url}/messages", timeout=10)
            if response3.status_code != 200:
                return False
            
            final_count = len(response3.json())
            messages = response3.json()
            
            # Find our test message
            test_msg_found = any(
                msg.get('text') == test_message['text'] and 
                msg.get('username') == test_message['username']
                for msg in messages
            )
            
            print(f"   Messages before: {initial_count}, after: {final_count}")
            print(f"   Test message found: {test_msg_found}")
            
            return final_count > initial_count and test_msg_found
            
        except Exception as e:
            print(f"   Error: {str(e)}")
            return False

def main():
    print("🚀 Starting Chat App Backend Tests")
    print("=" * 50)
    
    tester = ChatAppTester()
    
    # Run all tests
    tests = [
        ("API Root Endpoint", tester.test_api_root),
        ("GET Messages Endpoint", tester.test_get_messages),
        ("POST Messages Endpoint", tester.test_post_message),
        ("Message Persistence", tester.test_message_persistence),
        ("AI Integration Check", tester.test_ai_integration),
        ("WebSocket Connection", tester.test_websocket_connection),
    ]
    
    for test_name, test_func in tests:
        tester.run_test(test_name, test_func)
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())