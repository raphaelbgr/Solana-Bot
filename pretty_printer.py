from colorama import Fore, Back, Style, init
from datetime import datetime
from typing import Dict, Any

init(autoreset=True)

class PrettyPrinter:
    def __init__(self):
        self.transaction_count = 0
        
    def print_transaction_box(self, decoded_tx: Dict, token_analysis: Dict = None):
        """Print a beautiful formatted transaction box"""
        
        self.transaction_count += 1
        
        # Determine colors based on transaction type
        if decoded_tx.get('swap_type') == 'BUY':
            main_color = Fore.GREEN
            action_emoji = "🟢 BUY"
            box_color = Fore.GREEN
        elif decoded_tx.get('swap_type') == 'SELL':
            main_color = Fore.RED
            action_emoji = "🔴 SELL"
            box_color = Fore.RED
        else:
            main_color = Fore.YELLOW
            action_emoji = "🟡 SWAP"
            box_color = Fore.YELLOW
        
        # Format timestamp
        timestamp = decoded_tx.get('timestamp', datetime.now())
        if isinstance(timestamp, datetime):
            time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')
        else:
            time_str = str(timestamp)
        
        # Get SOL change
        sol_change = decoded_tx.get('sol_change', 0)
        sol_display = f"{abs(sol_change):.6f} SOL"
        
        # Start printing the box
        print(f"\n{box_color}{'═' * 80}{Style.RESET_ALL}")
        print(f"{box_color}║{Style.RESET_ALL} {main_color}{action_emoji} TRANSACTION DETECTED #{self.transaction_count}{Style.RESET_ALL}")
        print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
        
        # Transaction details
        print(f"{box_color}║{Style.RESET_ALL} {Fore.CYAN}📅 Time:{Style.RESET_ALL} {time_str}")
        print(f"{box_color}║{Style.RESET_ALL} {Fore.CYAN}🔗 Signature:{Style.RESET_ALL} {decoded_tx.get('signature', 'Unknown')}")
        
        if decoded_tx.get('dex_used'):
            print(f"{box_color}║{Style.RESET_ALL} {Fore.CYAN}🏪 DEX:{Style.RESET_ALL} {decoded_tx['dex_used']}")
        
        print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
        
        # Token details
        token_changes = decoded_tx.get('token_changes', [])
        
        if decoded_tx.get('swap_type') == 'BUY':
            print(f"{box_color}║{Style.RESET_ALL} {Fore.RED}💸 SPENT:{Style.RESET_ALL} {sol_display}")
            
            for token in token_changes:
                if token['change_type'] == 'BOUGHT':
                    print(f"{box_color}║{Style.RESET_ALL} {Fore.GREEN}✅ RECEIVED:{Style.RESET_ALL}")
                    self._print_token_details(token, box_color)
                    
        elif decoded_tx.get('swap_type') == 'SELL':
            for token in token_changes:
                if token['change_type'] == 'SOLD':
                    print(f"{box_color}║{Style.RESET_ALL} {Fore.RED}💔 SOLD:{Style.RESET_ALL}")
                    self._print_token_details(token, box_color)
            
            print(f"{box_color}║{Style.RESET_ALL} {Fore.GREEN}💰 RECEIVED:{Style.RESET_ALL} {sol_display}")
            
        else:
            # Generic swap
            for token in token_changes:
                if token['change_type'] == 'BOUGHT':
                    print(f"{box_color}║{Style.RESET_ALL} {Fore.GREEN}✅ RECEIVED:{Style.RESET_ALL}")
                elif token['change_type'] == 'SOLD':
                    print(f"{box_color}║{Style.RESET_ALL} {Fore.RED}💔 SOLD:{Style.RESET_ALL}")
                self._print_token_details(token, box_color)
        
        # Gas information
        gas_info = decoded_tx.get('gas_info', {})
        if gas_info.get('fee_sol', 0) > 0:
            print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
            self._print_gas_info(gas_info, box_color)
        
        # Frontrunning analysis (show for all BUY transactions)
        frontrun_analysis = decoded_tx.get('frontrun_analysis', {})
        if frontrun_analysis and decoded_tx.get('swap_type') == 'BUY':
            print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
            self._print_frontrun_analysis(frontrun_analysis, box_color)
        
        # Token analysis if available
        if token_analysis:
            print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
            self._print_token_analysis(token_analysis, box_color)
        
        # Explorer link
        print(f"{box_color}╟{'─' * 78}╢{Style.RESET_ALL}")
        print(f"{box_color}║{Style.RESET_ALL} {Fore.BLUE}🔍 Solscan:{Style.RESET_ALL} https://solscan.io/tx/{decoded_tx.get('signature', '')}")
        
        print(f"{box_color}{'═' * 80}{Style.RESET_ALL}")
    
    def _print_token_details(self, token: Dict, box_color: str):
        """Print token details in formatted way"""
        print(f"{box_color}║{Style.RESET_ALL}    {Fore.YELLOW}Token:{Style.RESET_ALL} {token['name']} ({token['symbol']})")
        print(f"{box_color}║{Style.RESET_ALL}    {Fore.YELLOW}Amount:{Style.RESET_ALL} {token['amount_formatted']}")
        print(f"{box_color}║{Style.RESET_ALL}    {Fore.YELLOW}Contract:{Style.RESET_ALL} {token['mint']}")
    
    def _print_token_analysis(self, analysis: Dict, box_color: str):
        """Print token risk analysis"""
        risk_score = analysis.get('risk_score', 'UNKNOWN')
        
        if risk_score == 'HIGH':
            risk_color = Fore.RED
            risk_emoji = "⚠️"
        elif risk_score == 'MEDIUM':
            risk_color = Fore.YELLOW
            risk_emoji = "⚡"
        else:
            risk_color = Fore.GREEN
            risk_emoji = "✅"
        
        print(f"{box_color}║{Style.RESET_ALL} {Fore.CYAN}📊 TOKEN ANALYSIS:{Style.RESET_ALL}")
        print(f"{box_color}║{Style.RESET_ALL}    {risk_emoji} Risk Level: {risk_color}{risk_score}{Style.RESET_ALL}")
        print(f"{box_color}║{Style.RESET_ALL}    ⏰ Token Age: {analysis.get('age_human', 'Unknown')}")
        
        mint_status = "🔒 Revoked" if analysis.get('mint_authority_revoked') else "🔓 Active"
        freeze_status = "🔒 Revoked" if analysis.get('freeze_authority_revoked') else "🔓 Active"
        
        print(f"{box_color}║{Style.RESET_ALL}    🏭 Mint Authority: {mint_status}")
        print(f"{box_color}║{Style.RESET_ALL}    ❄️  Freeze Authority: {freeze_status}")
        
        if analysis.get('risk_indicators'):
            indicators = ', '.join(analysis['risk_indicators'][:3])
            print(f"{box_color}║{Style.RESET_ALL}    ⚠️  Risks: {indicators}")
    
    def _print_gas_info(self, gas_info: Dict, box_color: str):
        """Print gas/fee information"""
        print(f"{box_color}║{Style.RESET_ALL} {Fore.CYAN}⛽ GAS INFO:{Style.RESET_ALL}")
        
        fee_sol = gas_info.get('fee_sol', 0)
        priority_fee = gas_info.get('priority_fee', 0)
        compute_units = gas_info.get('compute_units_consumed', 0)
        
        print(f"{box_color}║{Style.RESET_ALL}    💰 Transaction Fee: {fee_sol:.6f} SOL")
        
        if priority_fee > 0:
            priority_sol = priority_fee / 1_000_000_000
            print(f"{box_color}║{Style.RESET_ALL}    🚀 Priority Fee: {priority_sol:.6f} SOL")
        else:
            print(f"{box_color}║{Style.RESET_ALL}    🚀 Priority Fee: None (Standard)")
        
        if compute_units > 0:
            print(f"{box_color}║{Style.RESET_ALL}    💻 Compute Units: {compute_units:,}")
    
    def _print_frontrun_analysis(self, frontrun_analysis: Dict, box_color: str):
        """Print frontrunning analysis"""
        risk_level = frontrun_analysis.get('risk_level', 'LOW')
        
        # Color based on risk level
        if risk_level == 'HIGH':
            risk_color = Fore.RED
            risk_emoji = "🔴"
        elif risk_level == 'MEDIUM':
            risk_color = Fore.YELLOW
            risk_emoji = "🟡"
        else:
            risk_color = Fore.GREEN
            risk_emoji = "🟢"
        
        print(f"{box_color}║{Style.RESET_ALL} {Fore.MAGENTA}🏃 FRONTRUN ANALYSIS:{Style.RESET_ALL}")
        
        can_frontrun = frontrun_analysis.get('can_frontrun', False)
        if can_frontrun:
            print(f"{box_color}║{Style.RESET_ALL}    ✅ Frontrunnable: {Fore.GREEN}YES{Style.RESET_ALL}")
        else:
            print(f"{box_color}║{Style.RESET_ALL}    ❌ Frontrunnable: {Fore.RED}NO{Style.RESET_ALL}")
        
        print(f"{box_color}║{Style.RESET_ALL}    {risk_emoji} Competition Level: {risk_color}{risk_level}{Style.RESET_ALL}")
        
        # Show recommended gas to frontrun
        recommended_priority = frontrun_analysis.get('recommended_priority_fee', 0)
        if recommended_priority > 0:
            recommended_sol = recommended_priority / 1_000_000_000
            print(f"{box_color}║{Style.RESET_ALL}    💸 Recommended Priority Fee: {recommended_sol:.6f} SOL")
        
        total_gas = frontrun_analysis.get('estimated_gas_to_frontrun', 0)
        if total_gas > 0:
            total_gas_sol = total_gas / 1_000_000_000
            print(f"{box_color}║{Style.RESET_ALL}    ⛽ Total Gas to Frontrun: {total_gas_sol:.6f} SOL")
    
    def print_summary_line(self, decoded_tx: Dict):
        """Print a one-line summary for quick viewing"""
        timestamp = decoded_tx.get('timestamp', datetime.now())
        if isinstance(timestamp, datetime):
            time_str = timestamp.strftime('%H:%M:%S')
        else:
            time_str = str(timestamp)[:8]
        
        swap_type = decoded_tx.get('swap_type', 'UNKNOWN')
        
        # Get first token
        tokens = decoded_tx.get('token_changes', [])
        if tokens:
            token = tokens[0]
            token_str = f"{token['symbol']} ({token['amount_formatted']})"
        else:
            token_str = "Unknown Token"
        
        sol_change = decoded_tx.get('sol_change', 0)
        sol_str = f"{abs(sol_change):.4f} SOL"
        
        # Color based on type
        if swap_type == 'BUY':
            print(f"{Fore.GREEN}[{time_str}] 🟢 BOUGHT {token_str} for {sol_str}{Style.RESET_ALL}")
        elif swap_type == 'SELL':
            print(f"{Fore.RED}[{time_str}] 🔴 SOLD {token_str} for {sol_str}{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}[{time_str}] 🟡 SWAPPED {token_str}{Style.RESET_ALL}")
    
    def print_welcome_banner(self):
        """Print enhanced welcome banner"""
        banner = f"""
{Fore.CYAN}╔{'═' * 78}╗
║{' ' * 78}║
║{' ' * 20}{Fore.GREEN}🚀 SOLANA WALLET MONITOR PRO 🚀{Fore.CYAN}{' ' * 25}║
║{' ' * 78}║
╠{'═' * 78}╣
║ {Fore.YELLOW}📍 Tracking:{Fore.WHITE} {config.WALLET_ADDRESS}{' ' * (58 - len(config.WALLET_ADDRESS))}║
║ {Fore.YELLOW}🌐 Network:{Fore.WHITE} Solana Mainnet{' ' * 49}║
║ {Fore.YELLOW}📊 Mode:{Fore.WHITE} Real-Time WebSocket{' ' * 46}║
║ {Fore.YELLOW}💾 Logging:{Fore.WHITE} {config.CSV_LOG_FILE}{' ' * (56 - len(config.CSV_LOG_FILE))}║
╚{'═' * 78}╝{Style.RESET_ALL}
"""
        print(banner)
    
    def print_stats(self, total_transactions: int, total_buys: int, total_sells: int):
        """Print session statistics"""
        print(f"\n{Fore.CYAN}{'─' * 40}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}📊 SESSION STATS{Style.RESET_ALL}")
        print(f"Total Transactions: {total_transactions}")
        print(f"Buys: {Fore.GREEN}{total_buys}{Style.RESET_ALL}")
        print(f"Sells: {Fore.RED}{total_sells}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'─' * 40}{Style.RESET_ALL}")


# Import config at the end to avoid circular import
import config