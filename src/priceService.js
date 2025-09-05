import axios from 'axios';

export class PriceService {
    constructor() {
        this.solanaPrice = null;
        this.lastPriceUpdate = null;
        this.priceUpdateInterval = 60000;
    }
    
    async fetchSolanaPrice() {
        try {
            if (this.solanaPrice && this.lastPriceUpdate && 
                Date.now() - this.lastPriceUpdate < this.priceUpdateInterval) {
                return this.solanaPrice;
            }
            
            const response = await axios.get(
                'https://api.coingecko.com/api/v3/simple/price',
                {
                    params: {
                        ids: 'solana',
                        vs_currencies: 'usd'
                    }
                }
            );
            
            this.solanaPrice = response.data.solana.usd;
            this.lastPriceUpdate = Date.now();
            
            return this.solanaPrice;
        } catch (error) {
            console.error('Error fetching Solana price:', error.message);
            
            try {
                const backupResponse = await axios.get(
                    'https://api.binance.com/api/v3/ticker/price?symbol=SOLUSDT'
                );
                this.solanaPrice = parseFloat(backupResponse.data.price);
                this.lastPriceUpdate = Date.now();
                return this.solanaPrice;
            } catch (backupError) {
                console.error('Backup price fetch also failed:', backupError.message);
                return this.solanaPrice || 0;
            }
        }
    }
    
    convertSOLtoUSD(solAmount, solPrice = null) {
        const price = solPrice || this.solanaPrice || 0;
        return solAmount * price;
    }
    
    async getWalletUSDValue(balanceSOL) {
        const price = await this.fetchSolanaPrice();
        return this.convertSOLtoUSD(balanceSOL, price);
    }
    
    formatUSD(amount) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2,
            maximumFractionDigits: 4
        }).format(amount);
    }
    
    formatSOL(amount) {
        return `${amount.toFixed(9)} SOL`;
    }
}