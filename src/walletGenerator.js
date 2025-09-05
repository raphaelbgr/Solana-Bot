import { Keypair, PublicKey } from '@solana/web3.js';
import bs58 from 'bs58';

export class WalletGenerator {
    generateWallet() {
        const keypair = Keypair.generate();
        
        const wallet = {
            publicKey: keypair.publicKey.toString(),
            privateKey: bs58.encode(keypair.secretKey),
            keypair: keypair
        };
        
        return wallet;
    }
    
    generateMultipleWallets(count) {
        const wallets = [];
        for (let i = 0; i < count; i++) {
            wallets.push(this.generateWallet());
        }
        return wallets;
    }
    
    restoreFromPrivateKey(privateKeyString) {
        try {
            const secretKey = bs58.decode(privateKeyString);
            const keypair = Keypair.fromSecretKey(secretKey);
            
            return {
                publicKey: keypair.publicKey.toString(),
                privateKey: privateKeyString,
                keypair: keypair
            };
        } catch (error) {
            console.error('Error restoring wallet from private key:', error);
            return null;
        }
    }
}