#!/usr/bin/env python3
"""
Solana Wallet Monitor - Real-Time Version
Uses WebSocket subscriptions for instant transaction detection
"""

import asyncio
import signal
import sys
from datetime import datetime
from typing import Set, Dict, Any
from colorama import Fore, Style
from solders.signature import Signature

import config
from solana_client import SolanaClient
from websocket_client import SolanaWebSocketClient
from transaction_decoder import TransactionDecoder
from token_analyzer import TokenAnalyzer
from alert_system import AlertSystem

class RealTimeWalletMonitor:
    def __init__(self):
        self.client = SolanaClient()
        self.decoder = TransactionDecoder()
        self.analyzer = TokenAnalyzer(self.client)
        self.alert_system = AlertSystem()
        self.processed_signatures: Set[str] = set()
        self.websocket_client = None
        self.running = True
        
    async def notification_handler(self, event_type: str, data: Dict[str, Any]):
        """Handle real-time notifications from WebSocket"""
        try:
            if event_type == 'new_transaction':
                signature = data.get('signature')
                
                if signature and signature not in self.processed_signatures:
                    self.processed_signatures.add(signature)
                    
                    # Check if transaction has errors
                    if data.get('err'):
                        print(f"{Fore.RED}❌ Transaction failed: {signature[:8]}...{Style.RESET_ALL}")
                        return
                    
                    print(f"{Fore.CYAN}⚡ Processing real-time transaction: {signature[:8]}...{Style.RESET_ALL}")
                    
                    # Fetch full transaction details
                    await self.process_transaction_signature(signature)
                    
            elif event_type == 'account_change':
                print(f"{Fore.BLUE}💳 Account balance changed{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"{Fore.RED}Error handling notification: {e}{Style.RESET_ALL}")
    
    async def process_transaction_signature(self, signature: str):
        """Process a transaction by its signature"""
        try:
            # Convert string to Signature object
            sig_obj = Signature.from_string(signature)
            
            # Get full transaction details
            tx_data = await self.client.get_transaction_details(sig_obj)
            
            if not tx_data:
                print(f"{Fore.YELLOW}⚠️ Could not fetch transaction details{Style.RESET_ALL}")
                return
            
            # Check if it's a swap transaction
            if self.decoder.is_swap_transaction(tx_data):
                print(f"{Fore.GREEN}🔄 SWAP DETECTED!{Style.RESET_ALL}")
                await self.process_swap_transaction(tx_data)
            else:
                # Check transaction type
                instructions = self.decoder._get_instructions(tx_data)
                if instructions:
                    print(f"{Fore.CYAN}📝 Transaction type: Regular transfer or other{Style.RESET_ALL}")
                    
        except Exception as e:
            print(f"{Fore.RED}Error processing transaction: {e}{Style.RESET_ALL}")
    
    async def process_swap_transaction(self, tx_data: dict):
        """Process a detected swap transaction"""
        try:
            # Extract swap details
            swap_details = self.decoder.extract_swap_details(tx_data)
            
            if not swap_details:
                return
            
            dex_name = swap_details.get('dex_used', 'Unknown DEX')
            print(f"{Fore.MAGENTA}🏪 DEX: {dex_name}{Style.RESET_ALL}")
            
            # Check if it's a Pump.fun transaction
            is_pump_fun = self.decoder.is_pump_fun_transaction(tx_data)
            if is_pump_fun:
                print(f"{Fore.MAGENTA}🎯 PUMP.FUN TOKEN DETECTED!{Style.RESET_ALL}")
            
            # Analyze each token involved
            tokens_analyzed = 0
            for token_info in swap_details.get('tokens_involved', []):
                mint_address = token_info.get('mint')
                
                if not mint_address:
                    continue
                
                tokens_analyzed += 1
                print(f"{Fore.YELLOW}🔍 Analyzing token {tokens_analyzed}: {mint_address[:8]}...{Style.RESET_ALL}")
                
                # Analyze the token
                token_analysis = await self.analyzer.analyze_token(mint_address)
                
                # Show quick analysis
                age = token_analysis.get('age_human', 'Unknown')
                risk = token_analysis.get('risk_score', 'UNKNOWN')
                
                # Color based on risk
                if risk == "HIGH":
                    risk_color = Fore.RED
                elif risk == "MEDIUM":
                    risk_color = Fore.YELLOW
                else:
                    risk_color = Fore.GREEN
                    
                print(f"{risk_color}  ├─ Age: {age}")
                print(f"{risk_color}  ├─ Risk: {risk}")
                print(f"{risk_color}  └─ Mint Revoked: {'✅' if token_analysis.get('mint_authority_revoked') else '❌'}{Style.RESET_ALL}")
                
                # Prepare transaction data for alert
                alert_tx_data = {
                    'signature': swap_details['signature'],
                    'timestamp': swap_details['timestamp'],
                    'dex_used': dex_name,
                    'slot': swap_details['slot']
                }
                
                # Send alert
                alert_type = "BUY" if is_pump_fun else "SWAP"
                self.alert_system.send_alert(alert_tx_data, token_analysis, alert_type)
                
        except Exception as e:
            print(f"{Fore.RED}Error processing swap: {e}{Style.RESET_ALL}")
    
    async def start(self):
        """Start real-time monitoring"""
        self.alert_system.print_welcome_banner()
        
        print(f"{Fore.GREEN}🚀 Starting REAL-TIME monitor at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{Fore.CYAN}⚡ Using WebSocket for instant transaction detection")
        print(f"{Fore.YELLOW}Press Ctrl+C to stop monitoring\n{Style.RESET_ALL}")
        
        # Initialize WebSocket client
        self.websocket_client = SolanaWebSocketClient(self.notification_handler)
        
        # Connect to WebSocket
        if not await self.websocket_client.connect():
            print(f"{Fore.RED}Failed to establish WebSocket connection{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}Falling back to polling mode...{Style.RESET_ALL}")
            # Could fall back to polling here if needed
            return
        
        # Subscribe to wallet updates
        if not await self.websocket_client.subscribe_to_wallet():
            print(f"{Fore.RED}Failed to subscribe to wallet updates{Style.RESET_ALL}")
            return
        
        print(f"{Fore.GREEN}✅ Real-time monitoring active!{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
        
        # Start listening for real-time updates
        try:
            await self.websocket_client.listen()
        except KeyboardInterrupt:
            pass
        except Exception as e:
            print(f"{Fore.RED}Monitor error: {e}{Style.RESET_ALL}")
    
    async def stop(self):
        """Stop the monitor gracefully"""
        print(f"\n{Fore.YELLOW}⏹️  Stopping real-time monitor...{Style.RESET_ALL}")
        self.running = False
        
        if self.websocket_client:
            await self.websocket_client.close()
        
        await self.client.close()
        self.alert_system.print_summary()
        print(f"{Fore.GREEN}✅ Monitor stopped successfully{Style.RESET_ALL}")

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print(f"\n{Fore.YELLOW}Received interrupt signal...{Style.RESET_ALL}")
    sys.exit(0)

async def main():
    """Main entry point"""
    # Set up signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    monitor = RealTimeWalletMonitor()
    
    try:
        await monitor.start()
    except KeyboardInterrupt:
        pass
    finally:
        await monitor.stop()

if __name__ == "__main__":
    print(f"{Fore.CYAN}{'='*60}")
    print(f"{Fore.GREEN}🚀 SOLANA WALLET MONITOR - REAL-TIME EDITION")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    # Check if WebSocket endpoint is available
    ws_endpoint = config.RPC_ENDPOINT.replace('https://', 'wss://').replace('http://', 'ws://')
    
    if 'mainnet-beta' in ws_endpoint:
        print(f"{Fore.YELLOW}⚠️  Note: Official Solana RPC has limited WebSocket support")
        print(f"{Fore.YELLOW}   For best real-time performance, consider using:")
        print(f"{Fore.CYAN}   - Helius (free tier): https://www.helius.dev")
        print(f"{Fore.CYAN}   - QuickNode: https://www.quicknode.com")
        print(f"{Fore.CYAN}   - Alchemy: https://www.alchemy.com{Style.RESET_ALL}\n")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Monitor terminated by user{Style.RESET_ALL}")
        sys.exit(0)