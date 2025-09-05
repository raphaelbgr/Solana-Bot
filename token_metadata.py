import aiohttp
import json
from typing import Dict, Optional
from solders.pubkey import Pubkey
import base58

class TokenMetadata:
    def __init__(self):
        self.metadata_cache = {}
        self.token_list_cache = {}
        
    async def get_token_metadata(self, mint_address: str) -> Dict:
        """Fetch token metadata including name, symbol, and logo"""
        
        # Check cache first
        if mint_address in self.metadata_cache:
            return self.metadata_cache[mint_address]
        
        metadata = {
            'mint': mint_address,
            'symbol': mint_address[:4] + '...',  # Default shortened address
            'name': 'Unknown Token',
            'decimals': 9,
            'logo': None
        }
        
        try:
            # Try multiple sources for token metadata
            
            # 1. Try Jupiter token list (most comprehensive for Solana)
            jupiter_data = await self._fetch_jupiter_token(mint_address)
            if jupiter_data:
                metadata.update(jupiter_data)
            else:
                # 2. Try direct Metaplex metadata
                metaplex_data = await self._fetch_metaplex_metadata(mint_address)
                if metaplex_data:
                    metadata.update(metaplex_data)
                else:
                    # 3. Try Solana token list
                    token_list_data = await self._fetch_from_token_list(mint_address)
                    if token_list_data:
                        metadata.update(token_list_data)
            
            # Cache the result
            self.metadata_cache[mint_address] = metadata
            
        except Exception as e:
            print(f"Error fetching metadata for {mint_address[:8]}...: {e}")
        
        return metadata
    
    async def _fetch_jupiter_token(self, mint_address: str) -> Optional[Dict]:
        """Fetch token info from Jupiter API"""
        try:
            async with aiohttp.ClientSession() as session:
                # Jupiter V6 API endpoint
                url = f"https://token.jup.ag/v6/tokens?tokens={mint_address}"
                
                async with session.get(url, timeout=1.5) as response:  # Reduced timeout
                    if response.status == 200:
                        data = await response.json()
                        if data and len(data) > 0:
                            token = data[0]
                            return {
                                'symbol': token.get('symbol', 'Unknown'),
                                'name': token.get('name', 'Unknown Token'),
                                'decimals': token.get('decimals', 9),
                                'logo': token.get('logoURI')
                            }
        except:
            pass
        return None
    
    async def _fetch_metaplex_metadata(self, mint_address: str) -> Optional[Dict]:
        """Fetch metadata from Metaplex (for NFTs and some tokens)"""
        try:
            # This would require more complex implementation with Metaplex SDK
            # For now, returning None
            return None
        except:
            return None
    
    async def _fetch_from_token_list(self, mint_address: str) -> Optional[Dict]:
        """Fetch from cached Solana token list"""
        try:
            if not self.token_list_cache:
                async with aiohttp.ClientSession() as session:
                    # Solana Labs token list
                    url = "https://raw.githubusercontent.com/solana-labs/token-list/main/src/tokens/solana.tokenlist.json"
                    
                    async with session.get(url, timeout=3) as response:  # Reduced timeout
                        if response.status == 200:
                            data = await response.json()
                            # Create lookup by mint address
                            for token in data.get('tokens', []):
                                self.token_list_cache[token['address']] = {
                                    'symbol': token.get('symbol', 'Unknown'),
                                    'name': token.get('name', 'Unknown Token'),
                                    'decimals': token.get('decimals', 9),
                                    'logo': token.get('logoURI')
                                }
            
            return self.token_list_cache.get(mint_address)
            
        except:
            return None
    
    def format_token_amount(self, amount: str, decimals: int) -> str:
        """Format token amount with proper decimal places"""
        try:
            if not amount or amount == '0':
                return "0"
            
            # Convert string amount to float with decimals
            amount_float = float(amount) / (10 ** decimals)
            
            # Format based on size
            if amount_float >= 1_000_000:
                return f"{amount_float / 1_000_000:.2f}M"
            elif amount_float >= 1_000:
                return f"{amount_float / 1_000:.2f}K"
            elif amount_float >= 1:
                return f"{amount_float:.4f}"
            else:
                return f"{amount_float:.8f}"
                
        except:
            return amount
    
    def format_sol_amount(self, lamports: int) -> str:
        """Format SOL amount from lamports"""
        try:
            sol = lamports / 1_000_000_000  # 1 SOL = 10^9 lamports
            
            if sol >= 1000:
                return f"{sol:.2f} SOL"
            elif sol >= 1:
                return f"{sol:.4f} SOL"
            else:
                return f"{sol:.6f} SOL"
        except:
            return f"{lamports} lamports"