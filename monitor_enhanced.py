#!/usr/bin/env python3
"""
Enhanced Solana Wallet Monitor - Professional Edition
Real-time monitoring with detailed token information and beautiful formatting
"""

import asyncio
import signal
import sys
from datetime import datetime
from typing import Set, Dict, Any
from colorama import Fore, Back, Style
from solders.signature import Signature

import config
from solana_client import SolanaClient
from websocket_client import SolanaWebSocketClient
from enhanced_decoder import EnhancedTransactionDecoder
from token_analyzer import TokenAnalyzer
from token_metadata import TokenMetadata
from pretty_printer import PrettyPrinter
from alert_system import AlertSystem
from pending_detector import PendingTransactionDetector

class EnhancedWalletMonitor:
    def __init__(self):
        self.client = SolanaClient()
        self.decoder = EnhancedTransactionDecoder()
        self.analyzer = TokenAnalyzer(self.client)
        self.metadata_fetcher = TokenMetadata()
        self.printer = PrettyPrinter()
        self.alert_system = AlertSystem()
        self.pending_detector = PendingTransactionDetector()
        
        self.processed_signatures: Set[str] = set()
        self.websocket_client = None
        self.running = True
        
        # Statistics
        self.stats = {
            'total_transactions': 0,
            'total_buys': 0,
            'total_sells': 0,
            'total_swaps': 0,
            'total_sol_spent': 0,
            'total_sol_received': 0,
            'pending_detected': 0,
            'frontrun_opportunities': 0
        }
        
    async def pending_transaction_callback(self, pending_tx: Dict):
        """Handle frontrunnable pending transactions"""
        try:
            self.stats['pending_detected'] += 1
            
            frontrun_analysis = pending_tx.get('frontrun_analysis', {})
            if frontrun_analysis.get('can_frontrun', False):
                self.stats['frontrun_opportunities'] += 1
                
                # Display enhanced pending transaction alert
                print(f"\n{Back.RED}{Fore.WHITE}{'=' * 80}{Style.RESET_ALL}")
                print(f"{Back.RED}{Fore.WHITE}🚨 FRONTRUNNABLE PENDING BUY TRANSACTION DETECTED! 🚨{Style.RESET_ALL}")
                print(f"{Back.RED}{Fore.WHITE}{'=' * 80}{Style.RESET_ALL}")
                
                # Show transaction details
                print(f"{Fore.CYAN}📅 Detected At:{Style.RESET_ALL} {pending_tx.get('detected_at', 'Unknown')}")
                print(f"{Fore.CYAN}🔗 Signature:{Style.RESET_ALL} {pending_tx.get('signature', 'Unknown')}")
                
                # Token details
                token_changes = pending_tx.get('token_changes', [])
                if token_changes:
                    token = token_changes[0]
                    print(f"{Fore.YELLOW}🪙 Token:{Style.RESET_ALL} {token.get('name', 'Unknown')} ({token.get('symbol', 'Unknown')})")
                    print(f"{Fore.YELLOW}📄 Contract:{Style.RESET_ALL} {token.get('mint', 'Unknown')}")
                    print(f"{Fore.YELLOW}💰 Amount:{Style.RESET_ALL} {token.get('amount_formatted', 'Unknown')}")
                
                # SOL amount
                sol_amount = abs(pending_tx.get('sol_change', 0))
                print(f"{Fore.RED}💸 SOL Spent:{Style.RESET_ALL} {sol_amount:.6f} SOL")
                
                # Frontrunning details
                print(f"\n{Fore.MAGENTA}🏃 FRONTRUNNING ANALYSIS:{Style.RESET_ALL}")
                print(f"    ✅ Can Frontrun: {Fore.GREEN}YES{Style.RESET_ALL}")
                print(f"    🎯 Competition Level: {frontrun_analysis.get('risk_level', 'UNKNOWN')}")
                print(f"    📊 Confidence: {frontrun_analysis.get('confidence', 0)}%")
                
                # Cost calculations
                recommended_priority = frontrun_analysis.get('recommended_priority_fee', 0)
                if recommended_priority > 0:
                    recommended_sol = recommended_priority / 1_000_000_000
                    print(f"    💎 Recommended Priority Fee: {recommended_sol:.6f} SOL")
                
                total_gas = frontrun_analysis.get('estimated_gas_to_frontrun', 0)
                if total_gas > 0:
                    total_gas_sol = total_gas / 1_000_000_000
                    print(f"    ⛽ Total Gas to Frontrun: {total_gas_sol:.6f} SOL")
                
                time_window = frontrun_analysis.get('time_window_seconds', 0)
                if time_window > 0:
                    print(f"    ⏰ Time Window: ~{time_window:.1f} seconds")
                
                # Show reasons
                reasons = frontrun_analysis.get('frontrun_reasons', [])
                if reasons:
                    print(f"    📝 Reasons: {', '.join(reasons[:3])}")
                
                print(f"\n{Back.GREEN}{Fore.BLACK} 💡 OPPORTUNITY: Create competing transaction with higher priority fee! {Style.RESET_ALL}\n")
                
        except Exception as e:
            print(f"{Fore.RED}Error in pending callback: {e}{Style.RESET_ALL}")
        
    async def notification_handler(self, event_type: str, data: Dict[str, Any]):
        """Handle real-time notifications from WebSocket"""
        try:
            if event_type == 'new_transaction':
                signature = data.get('signature')
                
                if signature and signature not in self.processed_signatures:
                    self.processed_signatures.add(signature)
                    
                    # Skip failed transactions
                    if data.get('err'):
                        print(f"{Fore.RED}❌ Failed TX: {signature}{Style.RESET_ALL}")
                        return
                    
                    # Process the transaction
                    await self.process_transaction_signature(signature)
                    
            elif event_type == 'account_change':
                # Account balance changed - could be interesting
                pass
                
        except Exception as e:
            print(f"{Fore.RED}Error in notification handler: {e}{Style.RESET_ALL}")
    
    async def process_transaction_signature(self, signature: str):
        """Process a transaction with enhanced decoding"""
        try:
            # Convert string to Signature object
            sig_obj = Signature.from_string(signature)
            
            # Get full transaction details
            tx_data = await self.client.get_transaction_details(sig_obj)
            
            if not tx_data:
                return
            
            # Use enhanced decoder
            decoded_tx = await self.decoder.decode_swap_transaction(tx_data)
            
            if not decoded_tx:
                return
            
            # Check if it's a meaningful transaction (has token changes or is from a DEX)
            if decoded_tx.get('token_changes') or decoded_tx.get('dex_used'):
                await self.process_decoded_transaction(decoded_tx)
            
        except Exception as e:
            print(f"{Fore.RED}Error processing transaction: {e}{Style.RESET_ALL}")
    
    async def process_decoded_transaction(self, decoded_tx: Dict):
        """Process a decoded transaction with full details"""
        try:
            # Update statistics
            self.update_statistics(decoded_tx)
            
            # Get token analysis for the main token
            main_token_analysis = None
            token_changes = decoded_tx.get('token_changes', [])
            
            if token_changes:
                # Analyze the first token (usually the main one)
                first_token = token_changes[0]
                mint_address = first_token.get('mint')
                
                if mint_address:
                    main_token_analysis = await self.analyzer.analyze_token(mint_address)
            
            # Print beautiful formatted output
            self.printer.print_transaction_box(decoded_tx, main_token_analysis)
            
            # Also print summary line for quick viewing
            self.printer.print_summary_line(decoded_tx)
            
            # Log to CSV
            self.log_transaction(decoded_tx, main_token_analysis)
            
            # Special alerts for interesting conditions
            await self.check_special_conditions(decoded_tx, main_token_analysis)
            
        except Exception as e:
            print(f"{Fore.RED}Error processing decoded transaction: {e}{Style.RESET_ALL}")
    
    def update_statistics(self, decoded_tx: Dict):
        """Update running statistics"""
        self.stats['total_transactions'] += 1
        
        swap_type = decoded_tx.get('swap_type')
        sol_change = decoded_tx.get('sol_change', 0)
        
        if swap_type == 'BUY':
            self.stats['total_buys'] += 1
            self.stats['total_sol_spent'] += abs(sol_change)
        elif swap_type == 'SELL':
            self.stats['total_sells'] += 1
            self.stats['total_sol_received'] += abs(sol_change)
        else:
            self.stats['total_swaps'] += 1
    
    def log_transaction(self, decoded_tx: Dict, token_analysis: Dict = None):
        """Log transaction to CSV with enhanced data"""
        try:
            # Prepare enhanced alert data
            alert_data = {
                'signature': decoded_tx.get('signature'),
                'timestamp': decoded_tx.get('timestamp'),
                'dex_used': decoded_tx.get('dex_used', 'Unknown'),
                'swap_type': decoded_tx.get('swap_type'),
                'sol_change': decoded_tx.get('sol_change'),
                'tokens': decoded_tx.get('token_changes', [])
            }
            
            # Log each token involved
            for token in decoded_tx.get('token_changes', []):
                enhanced_analysis = {
                    'mint_address': token.get('mint'),
                    'symbol': token.get('symbol'),
                    'name': token.get('name'),
                    'amount': token.get('amount_formatted'),
                    'change_type': token.get('change_type')
                }
                
                if token_analysis:
                    enhanced_analysis.update(token_analysis)
                
                self.alert_system.send_alert(alert_data, enhanced_analysis, decoded_tx.get('swap_type', 'SWAP'))
                
        except Exception as e:
            print(f"{Fore.RED}Error logging transaction: {e}{Style.RESET_ALL}")
    
    async def check_special_conditions(self, decoded_tx: Dict, token_analysis: Dict = None):
        """Check for special conditions that warrant extra alerts"""
        
        # Alert for large transactions
        sol_change = abs(decoded_tx.get('sol_change', 0))
        if sol_change > 10:  # More than 10 SOL
            print(f"\n{Back.YELLOW}{Fore.BLACK} 🐋 WHALE ALERT! Large transaction: {sol_change:.2f} SOL {Style.RESET_ALL}\n")
        
        # Alert for very new tokens
        if token_analysis and token_analysis.get('age_seconds'):
            age = token_analysis.get('age_seconds', float('inf'))
            if age < 3600:  # Less than 1 hour old
                print(f"\n{Back.RED}{Fore.WHITE} 🆕 VERY NEW TOKEN! Age: {token_analysis.get('age_human')} {Style.RESET_ALL}\n")
        
        # Alert for Pump.fun tokens
        if decoded_tx.get('dex_used') and 'Pump.fun' in decoded_tx.get('dex_used', ''):
            print(f"\n{Back.MAGENTA}{Fore.WHITE} 🎯 PUMP.FUN TOKEN DETECTED! {Style.RESET_ALL}\n")
        
        # Alert for high risk tokens
        if token_analysis and token_analysis.get('risk_score') == 'HIGH':
            print(f"\n{Back.RED}{Fore.WHITE} ⚠️  HIGH RISK TOKEN DETECTED! {Style.RESET_ALL}\n")
    
    async def start(self):
        """Start enhanced monitoring"""
        self.printer.print_welcome_banner()
        
        print(f"{Fore.GREEN}🚀 Starting Enhanced Real-Time Monitor")
        print(f"{Fore.CYAN}⚡ WebSocket + Token Metadata + Risk Analysis")
        print(f"{Fore.YELLOW}📊 Full transaction details with amounts and token names")
        print(f"{Fore.YELLOW}Press Ctrl+C to stop monitoring\n{Style.RESET_ALL}")
        
        # Initialize WebSocket client
        self.websocket_client = SolanaWebSocketClient(self.notification_handler)
        
        # Connect to WebSocket
        if not await self.websocket_client.connect():
            print(f"{Fore.RED}Failed to establish WebSocket connection{Style.RESET_ALL}")
            return
        
        # Subscribe to wallet updates
        if not await self.websocket_client.subscribe_to_wallet():
            print(f"{Fore.RED}Failed to subscribe to wallet updates{Style.RESET_ALL}")
            return
        
        print(f"{Fore.GREEN}✅ Enhanced monitoring active! Waiting for transactions...{Style.RESET_ALL}")
        print(f"{Fore.MAGENTA}🔍 Pending transaction detection enabled - watching for frontrun opportunities!{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'=' * 80}{Style.RESET_ALL}\n")
        
        # Start pending transaction monitoring in parallel
        pending_task = asyncio.create_task(
            self.pending_detector.monitor_mempool(config.WALLET_ADDRESS, self.pending_transaction_callback)
        )
        
        # Start listening
        try:
            await asyncio.gather(
                self.websocket_client.listen(),
                pending_task
            )
        except KeyboardInterrupt:
            pending_task.cancel()
        except Exception as e:
            print(f"{Fore.RED}Monitor error: {e}{Style.RESET_ALL}")
            pending_task.cancel()
    
    async def stop(self):
        """Stop the monitor gracefully"""
        print(f"\n{Fore.YELLOW}⏹️  Stopping enhanced monitor...{Style.RESET_ALL}")
        self.running = False
        
        if self.websocket_client:
            await self.websocket_client.close()
        
        await self.client.close()
        
        # Print final statistics
        self.printer.print_stats(
            self.stats['total_transactions'],
            self.stats['total_buys'],
            self.stats['total_sells']
        )
        
        print(f"\n{Fore.CYAN}💰 Total SOL Spent: {self.stats['total_sol_spent']:.4f} SOL")
        print(f"{Fore.CYAN}💵 Total SOL Received: {self.stats['total_sol_received']:.4f} SOL{Style.RESET_ALL}")
        print(f"{Fore.MAGENTA}🔍 Pending Transactions Detected: {self.stats['pending_detected']}")
        print(f"{Fore.MAGENTA}🎯 Frontrun Opportunities Found: {self.stats['frontrun_opportunities']}{Style.RESET_ALL}")
        
        self.alert_system.print_summary()
        print(f"{Fore.GREEN}✅ Enhanced monitor stopped successfully{Style.RESET_ALL}")

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print(f"\n{Fore.YELLOW}Received interrupt signal...{Style.RESET_ALL}")
    sys.exit(0)

async def main():
    """Main entry point"""
    signal.signal(signal.SIGINT, signal_handler)
    
    monitor = EnhancedWalletMonitor()
    
    try:
        await monitor.start()
    except KeyboardInterrupt:
        pass
    finally:
        await monitor.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Monitor terminated by user{Style.RESET_ALL}")
        sys.exit(0)