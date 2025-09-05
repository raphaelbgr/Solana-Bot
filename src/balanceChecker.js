import { Connection, PublicKey, LAMPORTS_PER_SOL } from '@solana/web3.js';
import axios from 'axios';

export class BalanceChecker {
    constructor(rpcUrl) {
        this.connection = new Connection(rpcUrl, 'confirmed');
        this.rpcUrl = rpcUrl;
    }
    
    async checkSingleBalance(publicKeyString) {
        try {
            const publicKey = new PublicKey(publicKeyString);
            const balance = await this.connection.getBalance(publicKey);
            return {
                publicKey: publicKeyString,
                balanceLamports: balance,
                balanceSOL: balance / LAMPORTS_PER_SOL
            };
        } catch (error) {
            console.error(`Error checking balance for ${publicKeyString}:`, error.message);
            return {
                publicKey: publicKeyString,
                balanceLamports: 0,
                balanceSOL: 0,
                error: error.message
            };
        }
    }
    
    async checkBatchBalances(wallets, batchSize = 100) {
        const results = [];
        
        for (let i = 0; i < wallets.length; i += batchSize) {
            const batch = wallets.slice(i, i + batchSize);
            
            try {
                const batchRequests = batch.map((wallet, index) => ({
                    jsonrpc: "2.0",
                    id: i + index,
                    method: "getBalance",
                    params: [wallet.publicKey]
                }));
                
                const response = await axios.post(this.rpcUrl, batchRequests, {
                    headers: { 'Content-Type': 'application/json' }
                });
                
                const batchResults = response.data.map((res, index) => {
                    const wallet = batch[index];
                    if (res.error) {
                        return {
                            publicKey: wallet.publicKey,
                            privateKey: wallet.privateKey,
                            balanceLamports: 0,
                            balanceSOL: 0,
                            error: res.error.message
                        };
                    }
                    
                    const balanceLamports = res.result?.value || 0;
                    return {
                        publicKey: wallet.publicKey,
                        privateKey: wallet.privateKey,
                        balanceLamports: balanceLamports,
                        balanceSOL: balanceLamports / LAMPORTS_PER_SOL
                    };
                });
                
                results.push(...batchResults);
                
            } catch (error) {
                console.error(`Error in batch ${i / batchSize + 1}:`, error.message);
                
                for (const wallet of batch) {
                    const singleResult = await this.checkSingleBalance(wallet.publicKey);
                    results.push({
                        ...singleResult,
                        privateKey: wallet.privateKey
                    });
                }
            }
            
            if (i + batchSize < wallets.length) {
                await new Promise(resolve => setTimeout(resolve, 1000));
            }
        }
        
        return results;
    }
    
    async checkMultipleBalancesOptimized(wallets) {
        const MAX_BATCH_SIZE = 256;
        const batchSize = Math.min(wallets.length, MAX_BATCH_SIZE);
        
        const walletsWithBalance = [];
        const batches = [];
        
        for (let i = 0; i < wallets.length; i += batchSize) {
            batches.push(wallets.slice(i, i + batchSize));
        }
        
        console.log(`Checking ${wallets.length} wallets in ${batches.length} batches...`);
        
        for (let batchIndex = 0; batchIndex < batches.length; batchIndex++) {
            const batch = batches[batchIndex];
            const results = await this.checkBatchBalances(batch, batch.length);
            
            const withBalance = results.filter(r => r.balanceSOL > 0);
            walletsWithBalance.push(...withBalance);
            
            if (withBalance.length > 0) {
                console.log(`Batch ${batchIndex + 1}: Found ${withBalance.length} wallets with balance`);
            }
        }
        
        return walletsWithBalance;
    }
}