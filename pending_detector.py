import asyncio
import aiohttp
import json
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from enhanced_decoder import EnhancedTransactionDecoder
from token_analyzer import TokenAnalyzer
from token_metadata import TokenMetadata
import config

class PendingTransactionDetector:
    def __init__(self):
        self.decoder = EnhancedTransactionDecoder()
        self.token_analyzer = TokenAnalyzer()
        self.token_metadata = TokenMetadata()
        self.processed_signatures = set()
        self.pending_transactions = {}
        
    async def monitor_mempool(self, wallet_address: str, callback=None):
        """Monitor mempool for pending transactions targeting our wallet"""
        print(f"🔍 Starting mempool monitoring for wallet: {wallet_address}")
        
        while True:
            try:
                # Get recent signatures including pending ones
                recent_sigs = await self._get_recent_signatures(wallet_address, include_pending=True)
                
                for sig_info in recent_sigs:
                    signature = sig_info['signature']
                    
                    # Skip if we've already processed this
                    if signature in self.processed_signatures:
                        continue
                    
                    # Check if transaction is still pending
                    if sig_info.get('confirmationStatus') in [None, 'processed']:
                        await self._process_pending_transaction(signature, wallet_address, callback)
                    
                    self.processed_signatures.add(signature)
                
                # Clean old processed signatures (keep last 1000)
                if len(self.processed_signatures) > 1000:
                    old_sigs = list(self.processed_signatures)[:500]
                    for sig in old_sigs:
                        self.processed_signatures.remove(sig)
                
                await asyncio.sleep(0.5)  # Check every 500ms for fast response
                
            except Exception as e:
                print(f"❌ Error in mempool monitoring: {e}")
                await asyncio.sleep(1)
    
    async def _get_recent_signatures(self, wallet_address: str, include_pending: bool = True) -> List[Dict]:
        """Get recent transaction signatures for the wallet"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getSignaturesForAddress",
                    "params": [
                        wallet_address,
                        {
                            "limit": 10,  # Check last 10 transactions
                            "commitment": "processed" if include_pending else "confirmed"
                        }
                    ]
                }
                
                async with session.post(config.RPC_ENDPOINT, 
                                      json=payload, 
                                      timeout=3) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('result', [])
        except Exception as e:
            print(f"Error fetching signatures: {e}")
        
        return []
    
    async def _process_pending_transaction(self, signature: str, wallet_address: str, callback=None):
        """Process a potentially pending transaction"""
        try:
            # Get transaction details
            tx_data = await self._get_transaction_data(signature)
            if not tx_data:
                return
            
            # Check if transaction is still pending/unconfirmed
            meta = tx_data.get('meta')
            if not meta or meta.get('err'):
                return
            
            # Decode the transaction
            decoded_tx = await self.decoder.decode_transaction(tx_data, wallet_address)
            if not decoded_tx:
                return
            
            # Only process BUY transactions
            if decoded_tx.get('swap_type') != 'BUY':
                return
            
            # Add pending flag
            decoded_tx['is_pending'] = True
            decoded_tx['detected_at'] = datetime.now()
            
            # Perform frontrunning analysis
            frontrun_analysis = await self._analyze_frontrunning_opportunity(decoded_tx, tx_data)
            decoded_tx['frontrun_analysis'] = frontrun_analysis
            
            # Store pending transaction
            self.pending_transactions[signature] = decoded_tx
            
            # Only alert if frontrunnable
            if frontrun_analysis.get('can_frontrun', False):
                print(f"\n🚨 FRONTRUNNABLE PENDING BUY DETECTED!")
                print(f"Signature: {signature}")
                print(f"Token: {decoded_tx.get('token_changes', [{}])[0].get('symbol', 'Unknown')}")
                print(f"Amount: {decoded_tx.get('sol_change', 0):.6f} SOL")
                print(f"Est. Cost to Frontrun: {frontrun_analysis.get('estimated_gas_to_frontrun', 0) / 1_000_000_000:.6f} SOL")
                print(f"Recommended Priority: {frontrun_analysis.get('recommended_priority_fee', 0) / 1_000_000_000:.6f} SOL")
                print(f"⏰ Time Window: ~{frontrun_analysis.get('time_window_seconds', 0):.1f}s")
                
                if callback:
                    await callback(decoded_tx)
            
        except Exception as e:
            print(f"Error processing pending transaction {signature[:8]}...: {e}")
    
    async def _get_transaction_data(self, signature: str) -> Optional[Dict]:
        """Get transaction data by signature"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTransaction",
                    "params": [
                        signature,
                        {
                            "encoding": "json",
                            "commitment": "processed",  # Include pending transactions
                            "maxSupportedTransactionVersion": 0
                        }
                    ]
                }
                
                async with session.post(config.RPC_ENDPOINT, 
                                      json=payload, 
                                      timeout=2) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('result')
                        
        except Exception as e:
            print(f"Error fetching transaction data: {e}")
        
        return None
    
    async def _analyze_frontrunning_opportunity(self, decoded_tx: Dict, tx_data: Dict) -> Dict:
        """Analyze if this pending transaction can be frontrun and calculate costs"""
        
        analysis = {
            'can_frontrun': False,
            'risk_level': 'LOW',
            'confidence': 0,
            'recommended_priority_fee': 0,
            'estimated_gas_to_frontrun': 0,
            'time_window_seconds': 0,
            'frontrun_reasons': [],
            'blocking_factors': []
        }
        
        try:
            # Get transaction details
            meta = getattr(tx_data, 'meta', None) or tx_data.get('meta', {})
            message = getattr(tx_data.get('transaction', {}), 'message', None) or tx_data.get('transaction', {}).get('message', {})
            
            # Current transaction's priority fee
            current_priority_fee = 0
            instructions = message.get('instructions', [])
            
            # Look for compute budget instructions
            for instruction in instructions:
                program_id = instruction.get('programId', '')
                if program_id == 'ComputeBudget111111111111111111111111111111':  # Compute Budget Program
                    # This is a priority fee instruction
                    data = instruction.get('data', '')
                    if data and len(data) > 8:  # Has priority fee data
                        try:
                            # Decode compute unit price (simplified)
                            current_priority_fee = int.from_bytes(bytes.fromhex(data[8:16]), 'little')
                        except:
                            current_priority_fee = 5000  # Default assumption
            
            # If no explicit priority fee found, assume base fee
            if current_priority_fee == 0:
                current_priority_fee = 1000  # 1000 micro-lamports per compute unit
            
            # Check frontrunning criteria
            score = 0
            reasons = []
            blocking_factors = []
            
            # 1. Check if it's a token buy (required)
            if decoded_tx.get('swap_type') == 'BUY':
                score += 20
                reasons.append("Token purchase detected")
            else:
                blocking_factors.append("Not a buy transaction")
                analysis.update(analysis)
                return analysis
            
            # 2. Check DEX used (some are more frontrunnable)
            dex_used = decoded_tx.get('dex_used', '')
            if 'Jupiter' in dex_used:
                score += 15
                reasons.append("Jupiter aggregator (high competition)")
            elif 'Pump.fun' in dex_used:
                score += 25
                reasons.append("Pump.fun (highly frontrunnable)")
            elif any(dex in dex_used for dex in ['Orca', 'Raydium']):
                score += 10
                reasons.append("Popular DEX detected")
            
            # 3. Check transaction size (SOL amount)
            sol_amount = abs(decoded_tx.get('sol_change', 0))
            if sol_amount > 10:
                score += 20
                reasons.append(f"Large buy ({sol_amount:.2f} SOL)")
            elif sol_amount > 1:
                score += 10
                reasons.append(f"Medium buy ({sol_amount:.2f} SOL)")
            elif sol_amount < 0.1:
                blocking_factors.append("Buy too small to be profitable")
            
            # 4. Check current priority fee (low = easier to frontrun)
            if current_priority_fee < 5000:
                score += 15
                reasons.append("Low priority fee (easy to outbid)")
            elif current_priority_fee < 20000:
                score += 10
                reasons.append("Medium priority fee")
            else:
                score -= 5
                blocking_factors.append("High priority fee already set")
            
            # 5. Check for time-sensitive indicators
            # Check if it's a new token (more valuable to frontrun)
            token_changes = decoded_tx.get('token_changes', [])
            if token_changes:
                token = token_changes[0]
                mint_address = token.get('mint', '')
                
                # Quick heuristic: if token starts with certain patterns, likely new
                if mint_address.startswith(('pump', 'meme', 'new')) or len(mint_address) > 40:
                    score += 15
                    reasons.append("Potentially new/trending token")
            
            # 6. Check for slippage protection (indicates price sensitivity)
            if sol_amount > 5:  # Larger transactions more likely to have slippage impact
                score += 10
                reasons.append("Large transaction may impact price")
            
            # Calculate if frontrunnable (score >= 50)
            can_frontrun = score >= 50 and len(blocking_factors) == 0
            
            # Calculate risk level
            if score >= 70:
                risk_level = 'HIGH'
            elif score >= 50:
                risk_level = 'MEDIUM'
            else:
                risk_level = 'LOW'
            
            # Calculate recommended priority fee to outbid
            if can_frontrun:
                # Recommend 2-5x the current priority fee
                multiplier = min(5, max(2, score / 30))  # Scale based on score
                recommended_priority = int(current_priority_fee * multiplier)
                
                # Estimate compute units (typical range 100k-200k for swaps)
                estimated_compute_units = 150000
                
                # Calculate total gas cost
                estimated_gas = recommended_priority * estimated_compute_units
                
                # Add base transaction fee
                base_fee = 5000  # 5000 lamports base fee
                total_gas = estimated_gas + base_fee
                
                analysis.update({
                    'recommended_priority_fee': recommended_priority,
                    'estimated_gas_to_frontrun': total_gas,
                    'time_window_seconds': max(1, 10 - (score / 10))  # Higher score = less time
                })
            
            analysis.update({
                'can_frontrun': can_frontrun,
                'risk_level': risk_level,
                'confidence': min(100, score),
                'frontrun_reasons': reasons,
                'blocking_factors': blocking_factors,
                'current_priority_fee': current_priority_fee
            })
            
        except Exception as e:
            print(f"Error in frontrunning analysis: {e}")
            analysis['blocking_factors'].append(f"Analysis error: {str(e)}")
        
        return analysis
    
    def get_pending_count(self) -> int:
        """Get count of pending transactions being monitored"""
        return len(self.pending_transactions)
    
    def clear_old_pending(self, max_age_minutes: int = 5):
        """Clear old pending transactions that are likely confirmed or failed"""
        cutoff_time = datetime.now() - timedelta(minutes=max_age_minutes)
        
        old_signatures = [
            sig for sig, tx in self.pending_transactions.items()
            if tx.get('detected_at', datetime.now()) < cutoff_time
        ]
        
        for sig in old_signatures:
            del self.pending_transactions[sig]
            
        if old_signatures:
            print(f"🧹 Cleared {len(old_signatures)} old pending transactions")