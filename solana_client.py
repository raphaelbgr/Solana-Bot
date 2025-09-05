import asyncio
import json
from typing import List, Dict, Optional, Any
from datetime import datetime
import base58
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solders.pubkey import Pubkey
from solders.signature import Signature
from solana.rpc.types import TxOpts
import config

class SolanaClient:
    def __init__(self):
        self.client = AsyncClient(config.RPC_ENDPOINT)
        self.wallet_pubkey = Pubkey.from_string(config.WALLET_ADDRESS)
        
    async def get_recent_transactions(self, limit: int = 10) -> List[Dict]:
        """Get recent transactions for the monitored wallet"""
        try:
            # Get signatures for recent transactions
            response = await self.client.get_signatures_for_address(
                self.wallet_pubkey,
                limit=limit,
                commitment=Confirmed
            )
            
            if response.value:
                transactions = []
                for sig_info in response.value:
                    tx_data = await self.get_transaction_details(sig_info.signature)
                    if tx_data:
                        transactions.append(tx_data)
                return transactions
            return []
            
        except Exception as e:
            print(f"Error fetching transactions: {e}")
            return []
    
    async def get_transaction_details(self, signature: Signature) -> Optional[Dict]:
        """Get detailed transaction information"""
        try:
            response = await self.client.get_transaction(
                signature,
                encoding="jsonParsed",
                commitment=Confirmed,
                max_supported_transaction_version=0
            )
            
            if response.value:
                tx = response.value
                # Handle different response structures
                if hasattr(tx, 'transaction'):
                    transaction_data = tx.transaction
                else:
                    transaction_data = tx
                    
                return {
                    'signature': str(signature),
                    'slot': getattr(tx, 'slot', None),
                    'block_time': getattr(tx, 'block_time', None),
                    'meta': getattr(transaction_data, 'meta', None),
                    'transaction': transaction_data
                }
            return None
            
        except Exception as e:
            # Silently skip errors for missing transactions
            if "Transaction version" not in str(e):
                print(f"Warning: Could not fetch transaction {str(signature)[:8]}...")
            return None
    
    async def get_token_info(self, mint_address: str) -> Dict:
        """Get token information including mint and freeze authorities"""
        try:
            mint_pubkey = Pubkey.from_string(mint_address)
            
            # Get mint account info
            response = await self.client.get_account_info(
                mint_pubkey,
                encoding="jsonParsed",
                commitment=Confirmed
            )
            
            if response.value and response.value.data:
                parsed_data = response.value.data
                if hasattr(parsed_data, 'parsed'):
                    info = parsed_data.parsed.get('info', {})
                    return {
                        'mint_address': mint_address,
                        'decimals': info.get('decimals', 0),
                        'supply': info.get('supply', '0'),
                        'mint_authority': info.get('mintAuthority'),
                        'freeze_authority': info.get('freezeAuthority'),
                        'is_initialized': info.get('isInitialized', False)
                    }
            
            return {
                'mint_address': mint_address,
                'error': 'Could not fetch token info'
            }
            
        except Exception as e:
            return {
                'mint_address': mint_address,
                'error': str(e)
            }
    
    async def get_token_creation_time(self, mint_address: str) -> Optional[int]:
        """Get approximate token creation time by finding first mint transaction"""
        try:
            mint_pubkey = Pubkey.from_string(mint_address)
            
            # Get signatures for the mint address
            response = await self.client.get_signatures_for_address(
                mint_pubkey,
                limit=1000,  # Get many to find the oldest
                commitment=Confirmed
            )
            
            if response.value and len(response.value) > 0:
                # The last signature in the list should be the oldest
                oldest_sig = response.value[-1]
                if oldest_sig.block_time:
                    return oldest_sig.block_time
            
            return None
            
        except Exception as e:
            print(f"Error getting token creation time: {e}")
            return None
    
    async def close(self):
        """Close the client connection"""
        await self.client.close()