import csv
import os
from datetime import datetime
from typing import Dict, Optional
from colorama import Fore, Back, Style, init
import config

# Initialize colorama for cross-platform colored output
init(autoreset=True)

class AlertSystem:
    def __init__(self):
        self.csv_file = config.CSV_LOG_FILE
        self.alerts_sent = set()  # Track sent alerts to avoid duplicates
        self._initialize_csv()
    
    def _initialize_csv(self):
        """Initialize CSV file with headers if it doesn't exist"""
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([
                    'timestamp',
                    'signature',
                    'dex',
                    'token_mint',
                    'token_age',
                    'mint_revoked',
                    'freeze_revoked',
                    'risk_score',
                    'alert_type',
                    'details'
                ])
    
    def send_alert(self, transaction_data: Dict, token_analysis: Dict, alert_type: str = "BUY"):
        """Send alert for a detected transaction"""
        try:
            # Create alert ID to prevent duplicates
            alert_id = f"{transaction_data.get('signature')}_{token_analysis.get('mint_address')}"
            
            if alert_id in self.alerts_sent:
                return
            
            self.alerts_sent.add(alert_id)
            
            # Format alert message
            alert_message = self._format_alert_message(transaction_data, token_analysis, alert_type)
            
            # Print to console with colors
            self._print_console_alert(alert_message, token_analysis.get('risk_score', 'UNKNOWN'))
            
            # Log to CSV
            self._log_to_csv(transaction_data, token_analysis, alert_type)
            
        except Exception as e:
            print(f"Error sending alert: {e}")
    
    def _format_alert_message(self, tx_data: Dict, token_analysis: Dict, alert_type: str) -> str:
        """Format alert message for display"""
        timestamp = tx_data.get('timestamp', datetime.now())
        if isinstance(timestamp, datetime):
            time_str = timestamp.strftime('%H:%M:%S')
        else:
            time_str = str(timestamp)
        
        signature = tx_data.get('signature', 'Unknown')[:8]
        dex = tx_data.get('dex_used', 'Unknown DEX')
        
        mint = token_analysis.get('mint_address', 'Unknown')
        mint_short = mint[:8] + "..." if len(mint) > 8 else mint
        
        age = token_analysis.get('age_human', 'Unknown')
        risk = token_analysis.get('risk_score', 'UNKNOWN')
        
        # Build alert components
        parts = [
            f"🚨 [{time_str}]",
            f"Wallet {alert_type}",
            f"Token: {mint_short}",
            f"Age: {age}",
            f"Risk: {risk}",
            f"via {dex}",
            f"TX: {signature}..."
        ]
        
        # Add risk indicators if present
        indicators = token_analysis.get('risk_indicators', [])
        if indicators:
            parts.append(f"⚠️ {', '.join(indicators[:3])}")
        
        return " | ".join(parts)
    
    def _print_console_alert(self, message: str, risk_score: str):
        """Print colored alert to console based on risk score"""
        if risk_score == "HIGH":
            print(Fore.RED + Back.YELLOW + Style.BRIGHT + message + Style.RESET_ALL)
        elif risk_score == "MEDIUM":
            print(Fore.YELLOW + Style.BRIGHT + message + Style.RESET_ALL)
        else:
            print(Fore.GREEN + message + Style.RESET_ALL)
        
        # Print separator
        print(Fore.CYAN + "-" * 80 + Style.RESET_ALL)
    
    def _log_to_csv(self, tx_data: Dict, token_analysis: Dict, alert_type: str):
        """Log alert to CSV file"""
        try:
            with open(self.csv_file, 'a', newline='') as file:
                writer = csv.writer(file)
                
                timestamp = tx_data.get('timestamp', datetime.now())
                if isinstance(timestamp, datetime):
                    timestamp_str = timestamp.isoformat()
                else:
                    timestamp_str = str(timestamp)
                
                writer.writerow([
                    timestamp_str,
                    tx_data.get('signature', ''),
                    tx_data.get('dex_used', ''),
                    token_analysis.get('mint_address', ''),
                    token_analysis.get('age_human', ''),
                    token_analysis.get('mint_authority_revoked', ''),
                    token_analysis.get('freeze_authority_revoked', ''),
                    token_analysis.get('risk_score', ''),
                    alert_type,
                    ', '.join(token_analysis.get('risk_indicators', []))
                ])
        except Exception as e:
            print(f"Error logging to CSV: {e}")
    
    def print_summary(self):
        """Print summary of alerts sent"""
        print(f"\n{Fore.CYAN}📊 Alert Summary: {len(self.alerts_sent)} unique alerts sent")
        print(f"{Fore.CYAN}📄 Alerts logged to: {self.csv_file}{Style.RESET_ALL}")
    
    def print_welcome_banner(self):
        """Print welcome banner"""
        banner = f"""
{Fore.CYAN}{'='*60}
{Fore.GREEN}🔍 SOLANA WALLET MONITOR - ACTIVE
{Fore.YELLOW}📍 Tracking: {config.WALLET_ADDRESS[:8]}...
{Fore.YELLOW}🌐 RPC: {config.RPC_ENDPOINT[:30]}...
{Fore.YELLOW}📊 Logging to: {self.csv_file}
{Fore.CYAN}{'='*60}{Style.RESET_ALL}
        """
        print(banner)