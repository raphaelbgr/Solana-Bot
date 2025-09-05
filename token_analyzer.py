from typing import Dict, Optional
from datetime import datetime, timezone
import asyncio
from solana_client import SolanaClient
import config

class TokenAnalyzer:
    def __init__(self, solana_client: SolanaClient):
        self.client = solana_client
        
    async def analyze_token(self, mint_address: str) -> Dict:
        """Perform comprehensive token analysis"""
        try:
            # Get basic token info
            token_info = await self.client.get_token_info(mint_address)
            
            # Get token age
            creation_time = await self.client.get_token_creation_time(mint_address)
            token_age = self._calculate_token_age(creation_time)
            
            # Check authorities
            mint_authority_revoked = token_info.get('mint_authority') is None
            freeze_authority_revoked = token_info.get('freeze_authority') is None
            
            # Check if it's a bonding curve token
            is_bonding_curve = await self._check_bonding_curve(mint_address)
            
            analysis = {
                'mint_address': mint_address,
                'decimals': token_info.get('decimals', 0),
                'supply': token_info.get('supply', '0'),
                'creation_timestamp': creation_time,
                'age_seconds': token_age,
                'age_human': self._format_age(token_age),
                'mint_authority_revoked': mint_authority_revoked,
                'freeze_authority_revoked': freeze_authority_revoked,
                'both_authorities_revoked': mint_authority_revoked and freeze_authority_revoked,
                'is_bonding_curve': is_bonding_curve,
                'risk_indicators': []
            }
            
            # Add risk indicators
            if token_age and token_age < 3600:  # Less than 1 hour old
                analysis['risk_indicators'].append('VERY_NEW_TOKEN')
            elif token_age and token_age < 86400:  # Less than 1 day old
                analysis['risk_indicators'].append('NEW_TOKEN')
            
            if not mint_authority_revoked:
                analysis['risk_indicators'].append('MINT_AUTHORITY_ACTIVE')
            
            if not freeze_authority_revoked:
                analysis['risk_indicators'].append('FREEZE_AUTHORITY_ACTIVE')
            
            if is_bonding_curve:
                analysis['risk_indicators'].append('BONDING_CURVE_TOKEN')
            
            # Calculate risk score
            analysis['risk_score'] = self._calculate_risk_score(analysis)
            
            return analysis
            
        except Exception as e:
            return {
                'mint_address': mint_address,
                'error': str(e),
                'risk_indicators': ['ANALYSIS_FAILED']
            }
    
    def _calculate_token_age(self, creation_time: Optional[int]) -> Optional[int]:
        """Calculate token age in seconds"""
        if creation_time:
            current_time = datetime.now(timezone.utc).timestamp()
            return int(current_time - creation_time)
        return None
    
    def _format_age(self, age_seconds: Optional[int]) -> str:
        """Format age in human-readable format"""
        if not age_seconds:
            return "Unknown"
        
        if age_seconds < 60:
            return f"{age_seconds}s"
        elif age_seconds < 3600:
            minutes = age_seconds // 60
            return f"{minutes}m"
        elif age_seconds < 86400:
            hours = age_seconds // 3600
            return f"{hours}h"
        else:
            days = age_seconds // 86400
            return f"{days}d"
    
    async def _check_bonding_curve(self, mint_address: str) -> bool:
        """Check if token is associated with a bonding curve (Pump.fun style)"""
        try:
            # This is a simplified check - in reality, you'd want to check
            # for specific bonding curve program interactions
            # For now, we'll return False and you can enhance this later
            return False
        except:
            return False
    
    def _calculate_risk_score(self, analysis: Dict) -> str:
        """Calculate overall risk score based on indicators"""
        risk_points = 0
        
        indicators = analysis.get('risk_indicators', [])
        
        if 'VERY_NEW_TOKEN' in indicators:
            risk_points += 3
        elif 'NEW_TOKEN' in indicators:
            risk_points += 2
        
        if 'MINT_AUTHORITY_ACTIVE' in indicators:
            risk_points += 2
        
        if 'FREEZE_AUTHORITY_ACTIVE' in indicators:
            risk_points += 1
        
        if 'BONDING_CURVE_TOKEN' in indicators:
            risk_points += 2
        
        if risk_points >= 5:
            return "HIGH"
        elif risk_points >= 3:
            return "MEDIUM"
        else:
            return "LOW"
    
    def format_analysis_summary(self, analysis: Dict) -> str:
        """Format analysis results for display"""
        if 'error' in analysis:
            return f"Analysis failed: {analysis['error']}"
        
        summary = []
        summary.append(f"Token: {analysis['mint_address'][:8]}...")
        summary.append(f"Age: {analysis['age_human']}")
        summary.append(f"Mint Revoked: {'Yes' if analysis['mint_authority_revoked'] else 'No'}")
        summary.append(f"Freeze Revoked: {'Yes' if analysis['freeze_authority_revoked'] else 'No'}")
        
        if analysis.get('is_bonding_curve'):
            summary.append("Type: Bonding Curve Token")
        
        if analysis.get('risk_indicators'):
            summary.append(f"Risks: {', '.join(analysis['risk_indicators'])}")
        
        summary.append(f"Risk Score: {analysis.get('risk_score', 'UNKNOWN')}")
        
        return " | ".join(summary)