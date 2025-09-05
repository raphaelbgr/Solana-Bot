import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import config
from token_metadata import TokenMetadata

class EnhancedTransactionDecoder:
    def __init__(self):
        self.dex_programs = config.KNOWN_DEX_PROGRAMS
        self.metadata_fetcher = TokenMetadata()
        self.wallet_address = config.WALLET_ADDRESS
        
    async def decode_swap_transaction(self, tx_data: Dict) -> Optional[Dict]:
        """Enhanced swap transaction decoder with detailed token and amount info"""
        try:
            if not tx_data:
                return None
            
            # Extract basic transaction info
            result = {
                'signature': tx_data.get('signature'),
                'timestamp': self._get_timestamp(tx_data),
                'slot': tx_data.get('slot'),
                'success': self._is_successful(tx_data),
                'dex_used': None,
                'swap_type': None,  # BUY or SELL
                'tokens': {},
                'sol_change': 0,
                'token_changes': [],
                'raw_instructions': [],
                'gas_info': self._extract_gas_info(tx_data),
                'frontrun_analysis': None
            }
            
            # Get meta information
            meta = tx_data.get('meta', {})
            if not meta:
                return result
            
            # Calculate SOL balance change for wallet
            result['sol_change'] = self._calculate_sol_change(tx_data)
            
            # Extract token balance changes
            token_changes = self._extract_token_balance_changes(tx_data)
            
            # Identify tokens involved and amounts
            for token_change in token_changes:
                mint = token_change['mint']
                amount_change = token_change['amount_change']
                
                # Fetch token metadata (optional for speed)
                if config.ENABLE_TOKEN_NAMES:
                    try:
                        metadata = await asyncio.wait_for(
                            self.metadata_fetcher.get_token_metadata(mint), 
                            timeout=config.TOKEN_NAME_TIMEOUT
                        )
                    except asyncio.TimeoutError:
                        # Use basic metadata if API is slow
                        metadata = {
                            'symbol': mint[:4] + '...',
                            'name': 'Unknown Token',
                            'decimals': 9
                        }
                else:
                    # Skip API calls for maximum speed
                    metadata = {
                        'symbol': mint[:4] + '...',
                        'name': f'Token {mint[:8]}',
                        'decimals': 9
                    }
                
                token_info = {
                    'mint': mint,
                    'symbol': metadata.get('symbol', mint[:4] + '...'),
                    'name': metadata.get('name', 'Unknown Token'),
                    'decimals': metadata.get('decimals', 9),
                    'amount_raw': abs(amount_change),
                    'amount_formatted': self.metadata_fetcher.format_token_amount(
                        str(abs(amount_change)), 
                        metadata.get('decimals', 9)
                    ),
                    'change_type': 'BOUGHT' if amount_change > 0 else 'SOLD'
                }
                
                result['tokens'][mint] = token_info
                result['token_changes'].append(token_info)
            
            # Determine swap type and DEX
            result['dex_used'] = self._identify_dex(tx_data)
            result['swap_type'] = self._determine_swap_type(result)
            
            # Extract instruction details
            result['raw_instructions'] = self._get_instruction_summary(tx_data)
            
            # Analyze frontrunning potential
            result['frontrun_analysis'] = await self._analyze_frontrunning(result)
            
            return result
            
        except Exception as e:
            print(f"Error decoding transaction: {e}")
            return None
    
    def _calculate_sol_change(self, tx_data: Dict) -> float:
        """Calculate SOL balance change for the wallet"""
        try:
            meta = tx_data.get('meta', {})
            if not meta:
                return 0
            
            # Method 1: Check direct wallet balance change
            sol_change = self._get_wallet_balance_change(tx_data, meta)
            if abs(sol_change) > 0.000001:  # More than dust
                return sol_change
            
            # Method 2: Look for WSOL (Wrapped SOL) changes - common in DEX transactions
            wsol_change = self._get_wsol_balance_change(tx_data, meta)
            if abs(wsol_change) > 0.000001:
                return wsol_change
            
            # Method 3: Calculate from pre/post token balances of all tokens (estimate SOL value)
            estimated_sol = self._estimate_sol_from_token_changes(tx_data, meta)
            if abs(estimated_sol) > 0.000001:
                return estimated_sol
            
            # Method 4: Parse transaction logs for SOL amounts
            log_sol_change = self._parse_sol_from_logs(meta)
            if abs(log_sol_change) > 0.000001:
                return log_sol_change
                
            # If no SOL detected through any method, return 0
            # Don't show fake estimates
                
            return 0
            
        except Exception as e:
            print(f"Error calculating SOL change: {e}")
            return 0
    
    def _get_wallet_balance_change(self, tx_data: Dict, meta) -> float:
        """Get direct wallet SOL balance change"""
        try:
            pre_balances = getattr(meta, 'pre_balances', [])
            post_balances = getattr(meta, 'post_balances', [])
            
            transaction = tx_data.get('transaction', {})
            account_keys = []
            
            if hasattr(transaction, 'message'):
                if hasattr(transaction.message, 'account_keys'):
                    account_keys = [str(key) for key in transaction.message.account_keys]
            
            # Find wallet index
            wallet_index = -1
            for i, key in enumerate(account_keys):
                if key == self.wallet_address:
                    wallet_index = i
                    break
            
            if wallet_index != -1 and wallet_index < len(pre_balances) and wallet_index < len(post_balances):
                pre_bal = pre_balances[wallet_index]
                post_bal = post_balances[wallet_index]
                change_lamports = post_bal - pre_bal
                return change_lamports / 1_000_000_000
            
            return 0
        except:
            return 0
    
    def _get_wsol_balance_change(self, tx_data: Dict, meta) -> float:
        """Get Wrapped SOL balance change (common in DEX swaps)"""
        try:
            # WSOL mint address
            WSOL_MINT = "So11111111111111111111111111111111111111112"
            
            pre_token_balances = getattr(meta, 'pre_token_balances', []) or []
            post_token_balances = getattr(meta, 'post_token_balances', []) or []
            
            pre_wsol = 0
            post_wsol = 0
            
            # Find WSOL balances for our wallet
            for balance in pre_token_balances:
                owner = getattr(balance, 'owner', None)
                mint = getattr(balance, 'mint', None)
                if str(owner) == self.wallet_address and str(mint) == WSOL_MINT:
                    ui_token_amount = getattr(balance, 'ui_token_amount', None)
                    if ui_token_amount:
                        pre_wsol = float(getattr(ui_token_amount, 'ui_amount', 0) or 0)
            
            for balance in post_token_balances:
                owner = getattr(balance, 'owner', None)
                mint = getattr(balance, 'mint', None)
                if str(owner) == self.wallet_address and str(mint) == WSOL_MINT:
                    ui_token_amount = getattr(balance, 'ui_token_amount', None)
                    if ui_token_amount:
                        post_wsol = float(getattr(ui_token_amount, 'ui_amount', 0) or 0)
            
            wsol_change = post_wsol - pre_wsol
            return wsol_change
            
        except Exception as e:
            return 0
    
    def _parse_sol_from_logs(self, meta) -> float:
        """Parse SOL amounts from transaction logs"""
        try:
            log_messages = getattr(meta, 'log_messages', [])
            
            for log in log_messages:
                if isinstance(log, str):
                    # Look for common DEX swap messages that mention SOL amounts
                    if 'swap' in log.lower() and 'sol' in log.lower():
                        # Try to extract numbers from the log
                        import re
                        numbers = re.findall(r'(\d+\.?\d*)', log)
                        if numbers:
                            # This is a rough heuristic - in practice you'd want more specific parsing
                            try:
                                amount = float(numbers[0])
                                if amount > 0 and amount < 1000000:  # Reasonable SOL amount
                                    return amount
                            except:
                                continue
            
            return 0
        except:
            return 0
    
    def _estimate_sol_from_token_changes(self, tx_data: Dict, meta) -> float:
        """Parse actual SOL value from transaction inner instructions and logs"""
        try:
            # Look for actual SOL transfers in inner instructions
            sol_amount = self._parse_sol_from_inner_instructions(meta)
            if abs(sol_amount) > 0.000001:
                return sol_amount
            
            # Look for SOL amounts in transaction logs  
            sol_from_logs = self._parse_sol_amounts_from_logs(meta)
            if abs(sol_from_logs) > 0.000001:
                return sol_from_logs
            
            # Last resort - look for balance changes in all accounts (not just wallet)
            sol_from_all_balances = self._detect_sol_from_all_balance_changes(tx_data, meta)
            if abs(sol_from_all_balances) > 0.000001:
                return sol_from_all_balances
                
            return 0
        except Exception as e:
            return 0
    
    def _parse_sol_from_inner_instructions(self, meta) -> float:
        """Parse SOL transfers from inner instructions"""
        try:
            inner_instructions = getattr(meta, 'inner_instructions', [])
            
            for inner in inner_instructions:
                if hasattr(inner, 'instructions'):
                    for instruction in inner.instructions:
                        if hasattr(instruction, 'parsed'):
                            parsed = getattr(instruction, 'parsed', None)
                            if parsed and hasattr(parsed, 'type'):
                                # Look for system program transfers (SOL transfers)
                                if parsed.type == 'transfer':
                                    info = getattr(parsed, 'info', None)
                                    if info:
                                        source = getattr(info, 'source', '')
                                        destination = getattr(info, 'destination', '')
                                        lamports = getattr(info, 'lamports', 0)
                                        
                                        # Check if our wallet is involved in the transfer
                                        if source == self.wallet_address or destination == self.wallet_address:
                                            sol_amount = lamports / 1_000_000_000
                                            # If wallet is source, it's spending SOL (negative)
                                            # If wallet is destination, it's receiving SOL (positive)
                                            return -sol_amount if source == self.wallet_address else sol_amount
            return 0
        except:
            return 0
    
    def _parse_sol_amounts_from_logs(self, meta) -> float:
        """Parse actual SOL amounts from transaction logs"""
        try:
            log_messages = getattr(meta, 'log_messages', [])
            
            for log in log_messages:
                if isinstance(log, str):
                    # Look for specific patterns in Jupiter/DEX logs that show SOL amounts
                    import re
                    
                    # Pattern 1: "Transfer: 123456789 lamports"
                    transfer_match = re.search(r'Transfer:\s*(\d+)\s*lamports?', log)
                    if transfer_match:
                        lamports = int(transfer_match.group(1))
                        return lamports / 1_000_000_000
                    
                    # Pattern 2: "amount_in: 123456789" or "amount_out: 123456789" 
                    amount_match = re.search(r'amount_(?:in|out):\s*(\d+)', log)
                    if amount_match:
                        amount = int(amount_match.group(1))
                        # This could be lamports if it's a large number
                        if amount > 1000000:  # Likely lamports
                            return amount / 1_000_000_000
                    
                    # Pattern 3: Numbers followed by "SOL"
                    sol_match = re.search(r'(\d+\.?\d*)\s*SOL', log, re.IGNORECASE)
                    if sol_match:
                        return float(sol_match.group(1))
                        
            return 0
        except:
            return 0
    
    def _detect_sol_from_all_balance_changes(self, tx_data: Dict, meta) -> float:
        """Look at ALL account balance changes to find SOL movement"""
        try:
            pre_balances = getattr(meta, 'pre_balances', [])
            post_balances = getattr(meta, 'post_balances', [])
            
            transaction = tx_data.get('transaction', {})
            account_keys = []
            
            if hasattr(transaction, 'message'):
                if hasattr(transaction.message, 'account_keys'):
                    account_keys = [str(key) for key in transaction.message.account_keys]
            
            # Look for significant balance changes in any account (might be intermediate accounts)
            total_sol_moved = 0
            
            for i, (pre_bal, post_bal) in enumerate(zip(pre_balances, post_balances)):
                balance_change = post_bal - pre_bal
                
                # Skip small changes (fees, rent, etc.)
                if abs(balance_change) < 10000:  # Less than 0.00001 SOL
                    continue
                    
                # Skip the wallet's own balance (we already checked that)
                if i < len(account_keys) and account_keys[i] == self.wallet_address:
                    continue
                
                # Accumulate significant balance changes
                # This represents SOL moving through the transaction
                total_sol_moved += abs(balance_change)
            
            if total_sol_moved > 0:
                # Convert to SOL and return the total movement
                # This represents the scale of SOL involved in the transaction
                return total_sol_moved / 1_000_000_000
                
            return 0
        except:
            return 0
    
    def _extract_token_balance_changes(self, tx_data: Dict) -> List[Dict]:
        """Extract token balance changes for the wallet"""
        changes = []
        
        try:
            meta = tx_data.get('meta', {})
            if not meta:
                return changes
            
            # Handle solders object directly  
            pre_token_balances = getattr(meta, 'pre_token_balances', []) or []
            post_token_balances = getattr(meta, 'post_token_balances', []) or []
            
            # Create maps for easy lookup
            pre_balances_map = {}
            post_balances_map = {}
            
            for balance in pre_token_balances:
                owner = getattr(balance, 'owner', None)
                if str(owner) == self.wallet_address:
                    mint = getattr(balance, 'mint', None)
                    ui_token_amount = getattr(balance, 'ui_token_amount', None)
                    if ui_token_amount:
                        amount = int(getattr(ui_token_amount, 'amount', 0))
                        pre_balances_map[str(mint)] = amount
            
            for balance in post_token_balances:
                owner = getattr(balance, 'owner', None)
                if str(owner) == self.wallet_address:
                    mint = getattr(balance, 'mint', None)
                    ui_token_amount = getattr(balance, 'ui_token_amount', None)
                    if ui_token_amount:
                        amount = int(getattr(ui_token_amount, 'amount', 0))
                        post_balances_map[str(mint)] = amount
            
            # Calculate changes
            all_mints = set(list(pre_balances_map.keys()) + list(post_balances_map.keys()))
            
            for mint in all_mints:
                pre_amount = pre_balances_map.get(mint, 0)
                post_amount = post_balances_map.get(mint, 0)
                change = post_amount - pre_amount
                
                if change != 0:
                    changes.append({
                        'mint': mint,
                        'pre_amount': pre_amount,
                        'post_amount': post_amount,
                        'amount_change': change
                    })
            
        except Exception as e:
            print(f"Error extracting token changes: {e}")
        
        return changes
    
    def _identify_dex(self, tx_data: Dict) -> Optional[str]:
        """Identify which DEX was used"""
        try:
            instructions = self._get_instructions(tx_data)
            
            for instruction in instructions:
                program_id = self._get_program_id(instruction)
                if program_id in self.dex_programs:
                    return self.dex_programs[program_id]
            
            # Check inner instructions too
            meta = tx_data.get('meta', {})
            inner_instructions = meta.get('innerInstructions', [])
            
            for inner in inner_instructions:
                if 'instructions' in inner:
                    for inst in inner['instructions']:
                        program_id = self._get_program_id(inst)
                        if program_id in self.dex_programs:
                            return self.dex_programs[program_id]
            
            return None
            
        except:
            return None
    
    def _determine_swap_type(self, decoded_data: Dict) -> str:
        """Determine if it's a BUY or SELL based on SOL and token changes"""
        sol_change = decoded_data.get('sol_change', 0)
        token_changes = decoded_data.get('token_changes', [])
        
        # If SOL decreased and got tokens, it's a BUY
        # If SOL increased and lost tokens, it's a SELL
        
        if sol_change < 0:  # Spent SOL
            for change in token_changes:
                if change['change_type'] == 'BOUGHT':
                    return 'BUY'
        elif sol_change > 0:  # Received SOL
            for change in token_changes:
                if change['change_type'] == 'SOLD':
                    return 'SELL'
        
        # Default based on token changes
        for change in token_changes:
            if change['change_type'] == 'BOUGHT':
                return 'BUY'
            elif change['change_type'] == 'SOLD':
                return 'SELL'
        
        return 'SWAP'
    
    def _get_instructions(self, tx_data: Dict) -> List:
        """Get instructions from transaction data"""
        try:
            transaction = tx_data.get('transaction', {})
            if hasattr(transaction, 'message'):
                message = transaction.message
                if hasattr(message, 'instructions'):
                    return message.instructions
            return []
        except:
            return []
    
    def _get_program_id(self, instruction: Any) -> Optional[str]:
        """Get program ID from instruction"""
        try:
            if hasattr(instruction, 'program_id'):
                return str(instruction.program_id)
            elif hasattr(instruction, 'program'):
                return str(instruction.program)
            return None
        except:
            return None
    
    def _get_timestamp(self, tx_data: Dict) -> datetime:
        """Get timestamp from transaction"""
        block_time = tx_data.get('block_time')
        if block_time:
            return datetime.fromtimestamp(block_time, tz=timezone.utc)
        return datetime.now(timezone.utc)
    
    def _is_successful(self, tx_data: Dict) -> bool:
        """Check if transaction was successful"""
        meta = tx_data.get('meta', {})
        if not meta:
            return False
        return getattr(meta, 'err', None) is None
    
    def _get_instruction_summary(self, tx_data: Dict) -> List[str]:
        """Get summary of instructions executed"""
        summary = []
        
        try:
            instructions = self._get_instructions(tx_data)
            
            for instruction in instructions[:5]:  # Limit to first 5
                program_id = self._get_program_id(instruction)
                if program_id:
                    program_name = self.dex_programs.get(program_id, program_id[:8] + '...')
                    
                    if hasattr(instruction, 'parsed'):
                        parsed = instruction.parsed
                        if parsed and 'type' in parsed:
                            summary.append(f"{program_name}: {parsed['type']}")
                    else:
                        summary.append(program_name)
        except:
            pass
        
        return summary
    
    def _extract_gas_info(self, tx_data: Dict) -> Dict:
        """Extract gas/fee information from transaction"""
        gas_info = {
            'fee_lamports': 0,
            'fee_sol': 0,
            'compute_units_consumed': 0,
            'priority_fee': 0,
            'total_fee_sol': 0
        }
        
        try:
            meta = tx_data.get('meta', {})
            if not meta:
                return gas_info
            
            # Handle solders object directly
            gas_info['fee_lamports'] = getattr(meta, 'fee', 0)
            gas_info['fee_sol'] = gas_info['fee_lamports'] / 1_000_000_000
            
            # Get compute units consumed
            gas_info['compute_units_consumed'] = getattr(meta, 'compute_units_consumed', 0)
            
            # Estimate priority fee (this is approximate)
            base_fee = 5000  # Base fee in lamports (5000 lamports = 0.000005 SOL)
            if gas_info['fee_lamports'] > base_fee:
                gas_info['priority_fee'] = gas_info['fee_lamports'] - base_fee
            
            gas_info['total_fee_sol'] = gas_info['fee_sol']
            
        except Exception as e:
            print(f"Error extracting gas info: {e}")
        
        return gas_info
    
    async def _analyze_frontrunning(self, decoded_data: Dict) -> Dict:
        """Analyze frontrunning opportunities and required gas"""
        analysis = {
            'can_frontrun': False,
            'recommended_priority_fee': 0,
            'estimated_gas_to_frontrun': 0,
            'frontrun_profit_threshold': 0,
            'risk_level': 'LOW'
        }
        
        try:
            # Check if this is a buy transaction (frontrunning target)
            if decoded_data.get('swap_type') != 'BUY':
                return analysis
            
            gas_info = decoded_data.get('gas_info', {})
            sol_amount = abs(decoded_data.get('sol_change', 0))
            
            # For new tokens or small amounts, still analyze frontrunning potential
            # Even if SOL amount is small/zero, if there are tokens involved, it might be frontrunnable
            token_changes = decoded_data.get('token_changes', [])
            if not token_changes:
                return analysis
            
            current_priority_fee = gas_info.get('priority_fee', 0)
            current_total_fee = gas_info.get('fee_lamports', 5000)
            
            # Determine if transaction is actually frontrunnable based on realistic criteria
            analysis['can_frontrun'] = self._is_frontrunnable(decoded_data, gas_info, sol_amount, current_priority_fee)
            
            # Calculate recommended priority fee to frontrun (1.5x to 3x current)
            if current_priority_fee > 0:
                # If they used priority fee, we need to outbid significantly
                multiplier = 2.5 if sol_amount > 10 else 1.8
                recommended_priority = int(current_priority_fee * multiplier)
                analysis['risk_level'] = 'HIGH'
            else:
                # They used no priority fee, so small priority fee should work
                # Base it on token amount and newness
                if sol_amount > 1:  # Significant SOL amount
                    recommended_priority = 50_000   # 0.00005 SOL
                    analysis['risk_level'] = 'MEDIUM'
                else:
                    # For new tokens or small trades, smaller priority fee
                    recommended_priority = 10_000   # 0.00001 SOL
                    analysis['risk_level'] = 'LOW'
            
            # Calculate total estimated gas to frontrun
            base_transaction_fee = 5000  # Base Solana fee
            estimated_total_gas = base_transaction_fee + recommended_priority
            
            # For very small or zero SOL amounts, still allow frontrunning with small cost
            if sol_amount > 0:
                max_reasonable_gas = int(sol_amount * 0.1 * 1_000_000_000)  # 10% of transaction
                if max_reasonable_gas < 50_000:  # At least 0.00005 SOL threshold
                    max_reasonable_gas = 50_000
            else:
                # For zero/unknown SOL amount, set reasonable threshold
                max_reasonable_gas = 100_000  # 0.0001 SOL max cost to frontrun
            
            # Always allow frontrunning for token purchases, just warn if expensive
            if estimated_total_gas > max_reasonable_gas:
                analysis['risk_level'] = 'HIGH'  # Expensive to frontrun
            
            analysis['recommended_priority_fee'] = recommended_priority
            analysis['estimated_gas_to_frontrun'] = estimated_total_gas
            analysis['frontrun_profit_threshold'] = max_reasonable_gas
            
            # Additional analysis for specific DEXs
            dex_used = decoded_data.get('dex_used', '')
            if 'Pump.fun' in dex_used:
                analysis['risk_level'] = 'HIGH'  # Pump.fun is very competitive
                analysis['recommended_priority_fee'] *= 2  # Double the priority fee
            elif 'Jupiter' in dex_used:
                analysis['risk_level'] = 'MEDIUM'  # Jupiter has good routing, medium competition
            
        except Exception as e:
            print(f"Error in frontrunning analysis: {e}")
        
        return analysis
    
    def _is_frontrunnable(self, decoded_data: Dict, gas_info: Dict, sol_amount: float, current_priority_fee: int) -> bool:
        """Determine if a transaction is realistically frontrunnable"""
        try:
            # CRITERIA FOR FRONTRUNNABLE TRANSACTIONS
            
            # 1. Must be buying a significant amount (not dust)
            token_changes = decoded_data.get('token_changes', [])
            if not token_changes:
                return False
            
            # Check if token amounts are significant enough to frontrun profitably
            largest_token_change = max([abs(t.get('amount_change', 0)) for t in token_changes])
            if largest_token_change < 100:  # Less than 100 tokens probably not worth frontrunning
                return False
            
            # 2. Check transaction timing - very fast consecutive transactions are harder to frontrun
            # (This would need more complex logic with transaction timing data)
            
            # 3. Transaction cost vs potential profit analysis
            base_cost_to_frontrun = 15000  # Base cost in lamports (0.000015 SOL)
            if current_priority_fee > 0:
                # They're already using priority fees - need to outbid significantly
                cost_to_frontrun = int(current_priority_fee * 2.0) + 5000  # 2x their fee + base
            else:
                cost_to_frontrun = base_cost_to_frontrun
            
            # 4. DEX-specific analysis
            dex_used = decoded_data.get('dex_used') or ''
            if 'Pump.fun' in dex_used:
                # Pump.fun is HIGHLY competitive - need higher priority fees
                cost_to_frontrun *= 3
                # Only frontrun if it's a large transaction on Pump.fun
                if largest_token_change < 1000 and sol_amount < 0.1:
                    return False  # Too competitive for small trades
            
            # 5. Token age consideration
            # For very new tokens (< 5 minutes), frontrunning is more viable but riskier
            # This would need token analysis integration
            
            # 6. Economic viability check
            max_reasonable_cost = 0.001 * 1_000_000_000  # 0.001 SOL in lamports
            if sol_amount > 0:
                # Don't spend more than 10% of their transaction value on gas
                max_reasonable_cost = min(max_reasonable_cost, int(sol_amount * 0.1 * 1_000_000_000))
            
            if cost_to_frontrun > max_reasonable_cost:
                return False  # Too expensive to frontrun profitably
            
            # 7. Transaction complexity - simple transfers are easier to frontrun
            instructions_count = len(decoded_data.get('raw_instructions', []))
            if instructions_count > 5:  # Very complex transactions might be harder to replicate quickly
                return False
            
            # If we passed all checks, it's frontrunnable
            return True
            
        except Exception as e:
            # Conservative approach - if analysis fails, assume not frontrunnable
            return False
    
