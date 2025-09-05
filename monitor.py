#!/usr/bin/env python3
"""
Solana Wallet Monitor
Tracks a specified wallet for swap/buy transactions and alerts on token purchases
"""

import asyncio
import signal
import sys
from datetime import datetime
from typing import Set
from colorama import Fore, Style

import config
from solana_client import SolanaClient
from transaction_decoder import TransactionDecoder
from token_analyzer import TokenAnalyzer
from alert_system import AlertSystem

class WalletMonitor:
    def __init__(self):
        self.client = SolanaClient()
        self.decoder = TransactionDecoder()
        self.analyzer = TokenAnalyzer(self.client)
        self.alert_system = AlertSystem()
        self.processed_signatures: Set[str] = set()
        self.running = True
        
    async def start(self):
        """Start monitoring the wallet"""
        self.alert_system.print_welcome_banner()
        
        print(f"{Fore.GREEN}✅ Monitor started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{Fore.YELLOW}⏳ Polling every {config.POLL_INTERVAL_SECONDS} seconds...")
        print(f"{Fore.CYAN}Press Ctrl+C to stop monitoring\n{Style.RESET_ALL}")
        
        # Initial check
        await self.check_recent_transactions()
        
        # Main monitoring loop
        while self.running:
            try:
                await asyncio.sleep(config.POLL_INTERVAL_SECONDS)
                await self.check_recent_transactions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"{Fore.RED}Error in monitoring loop: {e}{Style.RESET_ALL}")
                await asyncio.sleep(5)  # Wait before retrying
    
    async def check_recent_transactions(self):
        """Check for recent transactions and process them"""
        try:
            # Get recent transactions
            transactions = await self.client.get_recent_transactions(limit=20)
            
            new_count = 0
            swap_count = 0
            
            for tx_data in transactions:
                signature = tx_data.get('signature')
                
                # Skip if we've already processed this transaction
                if signature in self.processed_signatures:
                    continue
                
                self.processed_signatures.add(signature)
                new_count += 1
                
                # Check if it's a swap transaction
                if self.decoder.is_swap_transaction(tx_data):
                    swap_count += 1
                    await self.process_swap_transaction(tx_data)
            
            if new_count > 0:
                print(f"{Fore.CYAN}📊 Processed {new_count} new transactions, {swap_count} swaps detected{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"{Fore.RED}Error checking transactions: {e}{Style.RESET_ALL}")
    
    async def process_swap_transaction(self, tx_data: dict):
        """Process a detected swap transaction"""
        try:
            # Extract swap details
            swap_details = self.decoder.extract_swap_details(tx_data)
            
            if not swap_details:
                return
            
            print(f"{Fore.YELLOW}🔄 Swap detected on {swap_details.get('dex_used', 'Unknown DEX')}")
            
            # Analyze each token involved
            for token_info in swap_details.get('tokens_involved', []):
                mint_address = token_info.get('mint')
                
                if not mint_address:
                    continue
                
                # Analyze the token
                token_analysis = await self.analyzer.analyze_token(mint_address)
                
                # Prepare transaction data for alert
                alert_tx_data = {
                    'signature': swap_details['signature'],
                    'timestamp': swap_details['timestamp'],
                    'dex_used': swap_details['dex_used'],
                    'slot': swap_details['slot']
                }
                
                # Determine alert type
                alert_type = "BUY"
                if token_info.get('type') == 'balance_change' and token_info.get('amount'):
                    # You could enhance this to determine if it's a buy or sell
                    # based on balance changes
                    pass
                
                # Send alert
                self.alert_system.send_alert(alert_tx_data, token_analysis, alert_type)
                
                # Special alert for Pump.fun tokens
                if self.decoder.is_pump_fun_transaction(tx_data):
                    print(f"{Fore.MAGENTA}🎯 PUMP.FUN token detected!{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"{Fore.RED}Error processing swap transaction: {e}{Style.RESET_ALL}")
    
    async def stop(self):
        """Stop the monitor gracefully"""
        print(f"\n{Fore.YELLOW}⏹️  Stopping monitor...{Style.RESET_ALL}")
        self.running = False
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
    
    monitor = WalletMonitor()
    
    try:
        await monitor.start()
    except KeyboardInterrupt:
        pass
    finally:
        await monitor.stop()

if __name__ == "__main__":
    # Run the async main function
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Monitor terminated by user{Style.RESET_ALL}")
        sys.exit(0)