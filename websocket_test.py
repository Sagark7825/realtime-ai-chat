import asyncio
import websockets
import json

async def test_websocket():
    uri = "wss://smart-chat-app-31.preview.emergentagent.com/api/ws/chat"
    
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully!")
            
            # Send a test message
            test_message = {
                "username": "WSTestUser",
                "text": "Hello from WebSocket test"
            }
            
            await websocket.send(json.dumps(test_message))
            print("✅ Message sent")
            
            # Wait for response
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                print(f"✅ Received response: {response}")
                
                # Wait for AI response
                ai_response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                print(f"✅ Received AI response: {ai_response}")
                
            except asyncio.TimeoutError:
                print("⚠️ Timeout waiting for response")
                
    except Exception as e:
        print(f"❌ WebSocket connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())