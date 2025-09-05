import asyncio
import json
import websockets
from typing import Callable, Optional, Dict, Any
from solders.pubkey import Pubkey
from solders.signature import Signature
from colorama import Fore, Style
import config

class SolanaWebSocketClient:
    def __init__(self, callback: Callable):
        # Convert HTTP endpoint to WebSocket endpoint
        self.ws_endpoint = config.RPC_ENDPOINT.replace('https://', 'wss://').replace('http://', 'ws://')
        self.wallet_pubkey = Pubkey.from_string(config.WALLET_ADDRESS)
        self.callback = callback
        self.websocket = None
        self.subscription_id = None
        self.running = False
        
    async def connect(self):
        """Connect to Solana WebSocket"""
        try:
            print(f"{Fore.YELLOW}🔌 Connecting to WebSocket: {self.ws_endpoint[:50]}...{Style.RESET_ALL}")
            self.websocket = await websockets.connect(
                self.ws_endpoint,
                ping_interval=20,
                ping_timeout=10,
                close_timeout=10
            )
            self.running = True
            print(f"{Fore.GREEN}✅ WebSocket connected successfully{Style.RESET_ALL}")
            return True
        except Exception as e:
            print(f"{Fore.RED}❌ Failed to connect to WebSocket: {e}{Style.RESET_ALL}")
            return False
    
    async def subscribe_to_wallet(self):
        """Subscribe to real-time transaction updates for the wallet"""
        if not self.websocket:
            print(f"{Fore.RED}WebSocket not connected{Style.RESET_ALL}")
            return False
            
        try:
            # Create subscription request for account changes
            subscribe_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "accountSubscribe",
                "params": [
                    str(self.wallet_pubkey),
                    {
                        "encoding": "jsonParsed",
                        "commitment": "confirmed"
                    }
                ]
            }
            
            await self.websocket.send(json.dumps(subscribe_request))
            response = await self.websocket.recv()
            response_data = json.loads(response)
            
            if 'result' in response_data:
                self.subscription_id = response_data['result']
                print(f"{Fore.GREEN}📡 Subscribed to wallet updates (ID: {self.subscription_id}){Style.RESET_ALL}")
                
                # Also subscribe to logs for the wallet to catch all transactions
                await self.subscribe_to_logs()
                return True
            else:
                print(f"{Fore.RED}Failed to subscribe: {response_data}{Style.RESET_ALL}")
                return False
                
        except Exception as e:
            print(f"{Fore.RED}Error subscribing to wallet: {e}{Style.RESET_ALL}")
            return False
    
    async def subscribe_to_logs(self):
        """Subscribe to transaction logs mentioning the wallet"""
        try:
            logs_request = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "logsSubscribe",
                "params": [
                    {
                        "mentions": [str(self.wallet_pubkey)]
                    },
                    {
                        "commitment": "confirmed"
                    }
                ]
            }
            
            await self.websocket.send(json.dumps(logs_request))
            response = await self.websocket.recv()
            response_data = json.loads(response)
            
            if 'result' in response_data:
                print(f"{Fore.GREEN}📡 Subscribed to transaction logs (ID: {response_data['result']}){Style.RESET_ALL}")
                return True
                
        except Exception as e:
            print(f"{Fore.YELLOW}Could not subscribe to logs: {e}{Style.RESET_ALL}")
            return False
    
    async def listen(self):
        """Listen for incoming WebSocket messages"""
        if not self.websocket:
            print(f"{Fore.RED}WebSocket not connected{Style.RESET_ALL}")
            return
            
        print(f"{Fore.CYAN}👂 Listening for real-time updates...{Style.RESET_ALL}")
        
        while self.running:
            try:
                message = await asyncio.wait_for(self.websocket.recv(), timeout=60)
                data = json.loads(message)
                
                # Check if it's a notification
                if 'method' in data:
                    await self.handle_notification(data)
                    
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                try:
                    await self.websocket.ping()
                except:
                    print(f"{Fore.YELLOW}⚠️ Connection lost, attempting to reconnect...{Style.RESET_ALL}")
                    await self.reconnect()
                    
            except websockets.exceptions.ConnectionClosed:
                print(f"{Fore.YELLOW}⚠️ WebSocket connection closed, reconnecting...{Style.RESET_ALL}")
                await self.reconnect()
                
            except Exception as e:
                print(f"{Fore.RED}Error in WebSocket listener: {e}{Style.RESET_ALL}")
                await asyncio.sleep(1)
    
    async def handle_notification(self, data: Dict[str, Any]):
        """Handle incoming notifications"""
        try:
            method = data.get('method')
            
            if method == 'accountNotification':
                # Account balance/data changed
                print(f"{Fore.YELLOW}💰 Account update detected{Style.RESET_ALL}")
                await self.callback('account_change', data.get('params', {}))
                
            elif method == 'logsNotification':
                # New transaction involving the wallet
                params = data.get('params', {})
                result = params.get('result', {})
                signature = result.get('value', {}).get('signature')
                
                if signature:
                    print(f"{Fore.GREEN}🔔 New transaction detected: {signature}{Style.RESET_ALL}")
                    await self.callback('new_transaction', {
                        'signature': signature,
                        'logs': result.get('value', {}).get('logs', []),
                        'err': result.get('value', {}).get('err')
                    })
                    
        except Exception as e:
            print(f"{Fore.RED}Error handling notification: {e}{Style.RESET_ALL}")
    
    async def reconnect(self):
        """Reconnect to WebSocket"""
        self.running = False
        if self.websocket:
            try:
                await self.websocket.close()
            except:
                pass
        
        await asyncio.sleep(2)
        
        if await self.connect():
            await self.subscribe_to_wallet()
            self.running = True
    
    async def close(self):
        """Close WebSocket connection"""
        self.running = False
        
        if self.websocket and self.subscription_id:
            try:
                # Unsubscribe
                unsubscribe_request = {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "accountUnsubscribe",
                    "params": [self.subscription_id]
                }
                await self.websocket.send(json.dumps(unsubscribe_request))
                await asyncio.sleep(0.5)
            except:
                pass
        
        if self.websocket:
            await self.websocket.close()
            print(f"{Fore.YELLOW}🔌 WebSocket connection closed{Style.RESET_ALL}")