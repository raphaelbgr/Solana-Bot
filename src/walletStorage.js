import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export class WalletStorage {
    constructor(outputFile = 'wallets_with_balance.json') {
        this.outputFile = path.join(path.dirname(__dirname), outputFile);
        this.tempFile = this.outputFile + '.tmp';
    }
    
    async loadExistingWallets() {
        try {
            const data = await fs.readFile(this.outputFile, 'utf-8');
            return JSON.parse(data);
        } catch (error) {
            if (error.code === 'ENOENT') {
                return [];
            }
            console.error('Error loading existing wallets:', error);
            return [];
        }
    }
    
    async saveWallet(walletData) {
        try {
            const existingWallets = await this.loadExistingWallets();
            
            const walletExists = existingWallets.some(
                w => w.publicKey === walletData.publicKey
            );
            
            if (!walletExists) {
                existingWallets.push({
                    ...walletData,
                    savedAt: new Date().toISOString()
                });
                
                await fs.writeFile(
                    this.tempFile,
                    JSON.stringify(existingWallets, null, 2)
                );
                
                await fs.rename(this.tempFile, this.outputFile);
                
                return true;
            }
            
            return false;
        } catch (error) {
            console.error('Error saving wallet:', error);
            return false;
        }
    }
    
    async saveMultipleWallets(wallets) {
        try {
            const existingWallets = await this.loadExistingWallets();
            const existingKeys = new Set(existingWallets.map(w => w.publicKey));
            
            const newWallets = wallets.filter(
                wallet => !existingKeys.has(wallet.publicKey)
            );
            
            if (newWallets.length > 0) {
                const timestamp = new Date().toISOString();
                const walletsWithTimestamp = newWallets.map(wallet => ({
                    ...wallet,
                    savedAt: timestamp
                }));
                
                const allWallets = [...existingWallets, ...walletsWithTimestamp];
                
                await fs.writeFile(
                    this.tempFile,
                    JSON.stringify(allWallets, null, 2)
                );
                
                await fs.rename(this.tempFile, this.outputFile);
                
                return newWallets.length;
            }
            
            return 0;
        } catch (error) {
            console.error('Error saving multiple wallets:', error);
            return 0;
        }
    }
    
    async getStatistics() {
        try {
            const wallets = await this.loadExistingWallets();
            
            if (wallets.length === 0) {
                return {
                    totalWallets: 0,
                    totalSOL: 0,
                    totalUSD: 0
                };
            }
            
            const totalSOL = wallets.reduce(
                (sum, wallet) => sum + (wallet.balanceSOL || 0), 
                0
            );
            
            const totalUSD = wallets.reduce(
                (sum, wallet) => sum + (wallet.balanceUSD || 0), 
                0
            );
            
            return {
                totalWallets: wallets.length,
                totalSOL,
                totalUSD,
                averageSOL: totalSOL / wallets.length,
                averageUSD: totalUSD / wallets.length
            };
        } catch (error) {
            console.error('Error getting statistics:', error);
            return {
                totalWallets: 0,
                totalSOL: 0,
                totalUSD: 0
            };
        }
    }
}