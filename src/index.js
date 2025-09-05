import dotenv from 'dotenv';
import chalk from 'chalk';
import ora from 'ora';
import { WalletGenerator } from './walletGenerator.js';
import { BalanceChecker } from './balanceChecker.js';
import { PriceService } from './priceService.js';
import { WalletStorage } from './walletStorage.js';

dotenv.config();

class SolanaWalletEducational {
    constructor() {
        this.walletGenerator = new WalletGenerator();
        this.balanceChecker = new BalanceChecker(
            process.env.SOLANA_RPC_URL || 'https://api.mainnet-beta.solana.com'
        );
        this.priceService = new PriceService();
        this.walletStorage = new WalletStorage(process.env.OUTPUT_FILE);
        
        this.config = {
            batchSize: parseInt(process.env.BATCH_SIZE) || 100,
            batchDelay: parseInt(process.env.BATCH_DELAY) || 1000,
            walletsToCheck: parseInt(process.env.WALLETS_TO_CHECK) || 1000,
            minUsdValue: parseFloat(process.env.MIN_USD_VALUE) || 0.01
        };
    }
    
    printBanner() {
        console.log(chalk.cyan('\n' + '='.repeat(60)));
        console.log(chalk.cyan.bold('  SOLANA WALLET EDUCATIONAL PROGRAM'));
        console.log(chalk.yellow('  For Educational Purposes Only'));
        console.log(chalk.cyan('='.repeat(60) + '\n'));
        
        console.log(chalk.white('This program demonstrates:'));
        console.log(chalk.gray('  • Cryptographic key generation'));
        console.log(chalk.gray('  • Blockchain RPC interaction'));
        console.log(chalk.gray('  • Batch processing techniques'));
        console.log(chalk.gray('  • API rate limiting strategies\n'));
        
        console.log(chalk.yellow('⚠️  WARNING: This is for educational purposes only.'));
        console.log(chalk.yellow('Never use this for unauthorized access to wallets.\n'));
    }
    
    printConfig() {
        console.log(chalk.blue('Configuration:'));
        console.log(chalk.gray(`  • RPC Endpoint: ${process.env.SOLANA_RPC_URL || 'Mainnet Beta'}`));
        console.log(chalk.gray(`  • Wallets to generate: ${this.config.walletsToCheck}`));
        console.log(chalk.gray(`  • Batch size: ${this.config.batchSize}`));
        console.log(chalk.gray(`  • Batch delay: ${this.config.batchDelay}ms`));
        console.log(chalk.gray(`  • Min USD value to save: $${this.config.minUsdValue}`));
        console.log(chalk.gray(`  • Output file: ${process.env.OUTPUT_FILE || 'wallets_with_balance.json'}\n`));
    }
    
    async run() {
        this.printBanner();
        this.printConfig();
        
        const spinner = ora('Fetching current SOL price...').start();
        
        try {
            const solPrice = await this.priceService.fetchSolanaPrice();
            spinner.succeed(`Current SOL price: ${this.priceService.formatUSD(solPrice)}`);
        } catch (error) {
            spinner.fail('Failed to fetch SOL price, continuing anyway...');
        }
        
        console.log(chalk.cyan('\n' + '─'.repeat(60) + '\n'));
        
        const totalWallets = this.config.walletsToCheck;
        const batchSize = Math.min(this.config.batchSize, 256);
        const numBatches = Math.ceil(totalWallets / batchSize);
        
        console.log(chalk.blue(`Processing ${totalWallets} wallets in ${numBatches} batches...\n`));
        
        let totalChecked = 0;
        let walletsWithBalance = [];
        
        for (let batch = 0; batch < numBatches; batch++) {
            const walletsInBatch = Math.min(batchSize, totalWallets - totalChecked);
            const batchSpinner = ora(`Batch ${batch + 1}/${numBatches}: Generating ${walletsInBatch} wallets...`).start();
            
            const generatedWallets = this.walletGenerator.generateMultipleWallets(walletsInBatch);
            
            batchSpinner.text = `Batch ${batch + 1}/${numBatches}: Checking balances...`;
            
            const results = await this.balanceChecker.checkBatchBalances(generatedWallets, walletsInBatch);
            
            const solPrice = await this.priceService.fetchSolanaPrice();
            
            const walletsWithFunds = results.filter(wallet => {
                if (wallet.balanceSOL > 0) {
                    wallet.balanceUSD = this.priceService.convertSOLtoUSD(wallet.balanceSOL, solPrice);
                    return wallet.balanceUSD >= this.config.minUsdValue;
                }
                return false;
            });
            
            if (walletsWithFunds.length > 0) {
                batchSpinner.succeed(
                    chalk.green(`Batch ${batch + 1}/${numBatches}: Found ${walletsWithFunds.length} wallets with balance!`)
                );
                
                for (const wallet of walletsWithFunds) {
                    console.log(chalk.yellow(`  💰 Found wallet with balance:`));
                    console.log(chalk.gray(`     Address: ${wallet.publicKey}`));
                    console.log(chalk.gray(`     Balance: ${this.priceService.formatSOL(wallet.balanceSOL)}`));
                    console.log(chalk.gray(`     USD Value: ${this.priceService.formatUSD(wallet.balanceUSD)}`));
                }
                
                walletsWithBalance.push(...walletsWithFunds);
                
                const savedCount = await this.walletStorage.saveMultipleWallets(walletsWithFunds);
                if (savedCount > 0) {
                    console.log(chalk.green(`  ✅ Saved ${savedCount} new wallets to file\n`));
                }
            } else {
                batchSpinner.succeed(
                    chalk.gray(`Batch ${batch + 1}/${numBatches}: No wallets with balance found`)
                );
            }
            
            totalChecked += walletsInBatch;
            
            if (batch < numBatches - 1) {
                await new Promise(resolve => setTimeout(resolve, this.config.batchDelay));
            }
        }
        
        console.log(chalk.cyan('\n' + '─'.repeat(60) + '\n'));
        
        console.log(chalk.blue.bold('Summary:'));
        console.log(chalk.white(`  • Total wallets generated: ${totalChecked}`));
        console.log(chalk.white(`  • Wallets with balance found: ${walletsWithBalance.length}`));
        
        if (walletsWithBalance.length > 0) {
            const totalSOL = walletsWithBalance.reduce((sum, w) => sum + w.balanceSOL, 0);
            const totalUSD = walletsWithBalance.reduce((sum, w) => sum + w.balanceUSD, 0);
            
            console.log(chalk.white(`  • Total SOL found: ${this.priceService.formatSOL(totalSOL)}`));
            console.log(chalk.white(`  • Total USD value: ${this.priceService.formatUSD(totalUSD)}`));
        }
        
        const stats = await this.walletStorage.getStatistics();
        console.log(chalk.blue('\nAll-time Statistics:'));
        console.log(chalk.gray(`  • Total saved wallets: ${stats.totalWallets}`));
        console.log(chalk.gray(`  • Total SOL: ${this.priceService.formatSOL(stats.totalSOL)}`));
        console.log(chalk.gray(`  • Total USD: ${this.priceService.formatUSD(stats.totalUSD)}`));
        
        console.log(chalk.cyan('\n' + '='.repeat(60) + '\n'));
        console.log(chalk.yellow('Educational demonstration complete.\n'));
    }
}

async function main() {
    try {
        const app = new SolanaWalletEducational();
        await app.run();
    } catch (error) {
        console.error(chalk.red('\n❌ Error:'), error.message);
        console.error(chalk.gray('\nStack trace:'), error.stack);
        process.exit(1);
    }
}

main();