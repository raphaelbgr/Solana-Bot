from typing import Dict, List, Optional, Any
from datetime import datetime
import base58
import config

class TransactionDecoder:
    def __init__(self):
        self.dex_programs = config.KNOWN_DEX_PROGRAMS
        
    def is_swap_transaction(self, tx_data: Dict) -> bool:
        """Check if transaction is a swap/buy transaction"""
        try:
            if not tx_data or 'transaction' not in tx_data:
                return False
                
            instructions = self._get_instructions(tx_data)
            
            for instruction in instructions:
                program_id = self._get_program_id(instruction)
                if program_id in self.dex_programs:
                    return True
                    
            return False
            
        except Exception as e:
            print(f"Error checking if swap transaction: {e}")
            return False
    
    def extract_swap_details(self, tx_data: Dict) -> Optional[Dict]:
        """Extract swap/buy details from transaction"""
        try:
            if not self.is_swap_transaction(tx_data):
                return None
            
            instructions = self._get_instructions(tx_data)
            swap_details = {
                'signature': tx_data.get('signature'),
                'timestamp': self._get_timestamp(tx_data),
                'slot': tx_data.get('slot'),
                'tokens_involved': [],
                'dex_used': None,
                'instructions': []
            }
            
            # Process each instruction
            for instruction in instructions:
                program_id = self._get_program_id(instruction)
                
                if program_id in self.dex_programs:
                    swap_details['dex_used'] = self.dex_programs[program_id]
                    
                    # Extract token mints from instruction
                    token_info = self._extract_tokens_from_instruction(instruction, tx_data)
                    if token_info:
                        swap_details['tokens_involved'].extend(token_info)
                
                # Store instruction type
                if hasattr(instruction, 'parsed'):
                    swap_details['instructions'].append({
                        'program': program_id,
                        'type': instruction.parsed.get('type', 'unknown')
                    })
            
            # Extract token transfers from logs
            token_transfers = self._extract_token_transfers(tx_data)
            for transfer in token_transfers:
                if transfer not in swap_details['tokens_involved']:
                    swap_details['tokens_involved'].append(transfer)
            
            return swap_details
            
        except Exception as e:
            print(f"Error extracting swap details: {e}")
            return None
    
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
    
    def _get_timestamp(self, tx_data: Dict) -> Optional[datetime]:
        """Get timestamp from transaction"""
        block_time = tx_data.get('block_time')
        if block_time:
            return datetime.fromtimestamp(block_time)
        return datetime.now()
    
    def _extract_tokens_from_instruction(self, instruction: Any, tx_data: Dict) -> List[Dict]:
        """Extract token information from instruction"""
        tokens = []
        
        try:
            # Check for parsed instruction info
            if hasattr(instruction, 'parsed') and instruction.parsed:
                info = instruction.parsed.get('info', {})
                
                # Check for mint field
                if 'mint' in info:
                    tokens.append({
                        'mint': info['mint'],
                        'type': 'direct_mint'
                    })
                
                # Check for token accounts
                if 'tokenAccount' in info:
                    tokens.append({
                        'account': info['tokenAccount'],
                        'type': 'token_account'
                    })
            
            # Check instruction accounts for token mints
            if hasattr(instruction, 'accounts'):
                # This would need more sophisticated parsing based on the DEX
                pass
                
        except Exception as e:
            print(f"Error extracting tokens from instruction: {e}")
        
        return tokens
    
    def _extract_token_transfers(self, tx_data: Dict) -> List[Dict]:
        """Extract token transfers from transaction logs and balance changes"""
        transfers = []
        
        try:
            meta = tx_data.get('meta', {})
            
            # Check pre and post token balances
            pre_balances = meta.get('preTokenBalances', [])
            post_balances = meta.get('postTokenBalances', [])
            
            # Track token mints involved in balance changes
            mints_seen = set()
            
            for balance in pre_balances + post_balances:
                if balance and 'mint' in balance:
                    mint = balance['mint']
                    if mint not in mints_seen:
                        mints_seen.add(mint)
                        transfers.append({
                            'mint': mint,
                            'type': 'balance_change',
                            'owner': balance.get('owner'),
                            'amount': balance.get('uiTokenAmount', {}).get('uiAmountString')
                        })
            
            # Check inner instructions for additional token activity
            inner_instructions = meta.get('innerInstructions', [])
            for inner in inner_instructions:
                if 'instructions' in inner:
                    for inst in inner['instructions']:
                        if hasattr(inst, 'parsed'):
                            parsed = inst.parsed
                            if parsed and 'info' in parsed:
                                info = parsed['info']
                                if 'mint' in info:
                                    mint = info['mint']
                                    if mint not in mints_seen:
                                        mints_seen.add(mint)
                                        transfers.append({
                                            'mint': mint,
                                            'type': 'inner_instruction'
                                        })
            
        except Exception as e:
            print(f"Error extracting token transfers: {e}")
        
        return transfers
    
    def is_pump_fun_transaction(self, tx_data: Dict) -> bool:
        """Check if transaction involves Pump.fun"""
        instructions = self._get_instructions(tx_data)
        
        for instruction in instructions:
            program_id = self._get_program_id(instruction)
            if program_id in [config.PUMP_FUN_PROGRAM, config.PUMP_FUN_BONDING_CURVE]:
                return True
        
        return False