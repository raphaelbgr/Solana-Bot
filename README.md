# 🚀 Solana Wallet Monitor Pro

**Advanced Real-Time Solana Transaction Monitoring with Frontrunning Detection**

A sophisticated Python-based monitoring system that tracks Solana wallet transactions in real-time, providing detailed token analysis, risk assessment, and frontrunning opportunity detection.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Solana](https://img.shields.io/badge/blockchain-Solana-purple.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## 🌟 Key Features

### 📡 Real-Time Monitoring
- **WebSocket Integration**: Instant transaction detection via Solana WebSocket
- **Mempool Scanning**: Detects pending transactions before confirmation
- **Multi-DEX Support**: Monitors Jupiter, Orca, Raydium, Pump.fun, and more

### 🎯 Frontrunning Detection
- **Pending Transaction Analysis**: Identifies frontrunnable BUY transactions
- **Cost Calculation**: Precise gas fee estimates to outbid competitors  
- **Time Window Analysis**: Shows available time to create competing transactions
- **Priority Fee Optimization**: Recommends optimal priority fees (2-5x multipliers)

### 📊 Advanced Analytics
- **Token Risk Analysis**: Age, authority status, bonding curve detection
- **Metadata Fetching**: Automatic token name/symbol resolution
- **Transaction Classification**: BUY/SELL detection with accurate SOL amounts
- **Performance Tracking**: Real-time statistics and session summaries

### 🎨 Beautiful Output
- **Colorized Console**: Eye-catching formatted transaction boxes
- **Full Address Display**: Complete transaction signatures and contract addresses
- **Alert System**: Special notifications for whales, new tokens, high-risk trades
- **CSV Logging**: Persistent transaction history

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   WebSocket     │    │   Mempool       │    │   Enhanced      │
│   Client        │───▶│   Monitor       │───▶│   Decoder       │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Token         │    │   Frontrun      │    │   Pretty        │
│   Analyzer      │    │   Detector      │    │   Printer       │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📦 Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Internet connection for RPC access

### Quick Setup
```bash
# Clone the repository
git clone git@github.com:raphaelbgr/Solana-Bot.git
cd Solana-Bot

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit configuration (add your wallet address)
nano .env
```

### Dependencies
```bash
pip install aiohttp asyncio websockets colorama python-dotenv solders base58
```

## ⚙️ Configuration

### Environment Variables (`.env`)
```bash
# Target wallet to monitor
WALLET_ADDRESS=YOUR_WALLET_ADDRESS_HERE

# RPC endpoint (choose one)
RPC_ENDPOINT=https://api.mainnet-beta.solana.com

# Performance settings
POLL_INTERVAL_SECONDS=2
ENABLE_TOKEN_NAMES=true
TOKEN_NAME_TIMEOUT=2.0

# Logging
CSV_LOG_FILE=wallet_alerts.csv
```

### RPC Endpoints Options
```bash
# Free endpoints
RPC_ENDPOINT=https://api.mainnet-beta.solana.com
RPC_ENDPOINT=https://solana-mainnet.g.alchemy.com/v2/demo
RPC_ENDPOINT=https://rpc.ankr.com/solana

# Premium endpoints (better performance)
# Helius: https://www.helius.dev
# QuickNode: https://www.quicknode.com
# Alchemy: https://www.alchemy.com
```

## 🚀 Usage

### Basic Monitoring
```bash
python monitor_enhanced.py
```

### Expected Output
```
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                    🚀 SOLANA WALLET MONITOR PRO 🚀                         ║
║                                                                              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ 📍 Tracking: ArVL4GFMtRPJMVKoYKAAR8VQSs4sEU6i166kchZSCGv8                   ║
║ 🌐 Network: Solana Mainnet                                                  ║
║ 📊 Mode: Real-Time WebSocket                                                ║
║ 💾 Logging: wallet_alerts.csv                                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

🚀 Starting Enhanced Real-Time Monitor
⚡ WebSocket + Token Metadata + Risk Analysis
📊 Full transaction details with amounts and token names
🔍 Pending transaction detection enabled - watching for frontrun opportunities!
```

### Sample Transaction Detection
```
════════════════════════════════════════════════════════════════════════════════
║ 🟢 BUY TRANSACTION DETECTED #1
╟──────────────────────────────────────────────────────────────────────────────╢
║ 📅 Time: 2024-01-15 10:30:45 UTC
║ 🔗 Signature: 5J7...8wK (full signature displayed)
║ 🏪 DEX: Jupiter V6
╟──────────────────────────────────────────────────────────────────────────────╢
║ 💸 SPENT: 3.314485 SOL
║ ✅ RECEIVED:
║    Token: SomeToken (TOKEN)
║    Amount: 1,234.5678 TOKEN
║    Contract: 8H3...2mV
╟──────────────────────────────────────────────────────────────────────────────╢
║ 🏃 FRONTRUN ANALYSIS:
║    ✅ Frontrunnable: YES
║    🟡 Competition Level: MEDIUM
║    💸 Recommended Priority Fee: 0.012000 SOL
║    ⛽ Total Gas to Frontrun: 0.015000 SOL
╟──────────────────────────────────────────────────────────────────────────────╢
║ 📊 TOKEN ANALYSIS:
║    ✅ Risk Level: LOW
║    ⏰ Token Age: 2 hours
║    🏭 Mint Authority: 🔒 Revoked
║    ❄️  Freeze Authority: 🔒 Revoked
║ 🔍 Solscan: https://solscan.io/tx/5J7...8wK
════════════════════════════════════════════════════════════════════════════════
```

### Frontrun Opportunity Alert
```
🚨 FRONTRUNNABLE PENDING BUY TRANSACTION DETECTED! 🚨
📅 Detected At: 2024-01-15 10:30:45
🔗 Signature: 2H4...9pL
🪙 Token: PumpToken (PUMP)
💸 SOL Spent: 5.234567 SOL
🏃 FRONTRUNNING ANALYSIS:
    ✅ Can Frontrun: YES
    🎯 Competition Level: HIGH
    💎 Recommended Priority Fee: 0.025000 SOL
    ⛽ Total Gas to Frontrun: 0.030000 SOL
    ⏰ Time Window: ~2.1 seconds
💡 OPPORTUNITY: Create competing transaction with higher priority fee!
```

## 📁 Project Structure

```
Solana-Bot/
├── README.md                 # This documentation
├── requirements.txt          # Python dependencies
├── .env                     # Configuration file
├── .gitignore              # Git ignore rules
│
├── monitor_enhanced.py      # Main monitoring application
├── pending_detector.py      # Frontrunning detection engine
├── enhanced_decoder.py      # Transaction decoder
├── websocket_client.py      # WebSocket connection handler
├── solana_client.py        # RPC client wrapper
│
├── token_analyzer.py        # Token risk analysis
├── token_metadata.py        # Token name/symbol fetcher
├── pretty_printer.py        # Formatted output system
├── alert_system.py          # CSV logging & alerts
│
└── config.py               # Configuration manager
```

## 🎯 Frontrunning Analysis Criteria

The system uses a sophisticated 7-point scoring system:

| Criteria | Points | Description |
|----------|--------|-------------|
| **Transaction Type** | 20 | Must be BUY transaction |
| **DEX Platform** | 10-25 | Pump.fun (25), Jupiter (15), Others (10) |
| **Transaction Size** | 10-20 | Large (>10 SOL), Medium (>1 SOL) |
| **Priority Fee** | 5-15 | Low fees easier to outbid |
| **Token Type** | 15 | New/trending token detection |
| **Price Impact** | 10 | Large transactions affect price |
| **Time Sensitivity** | Variable | Based on competition level |

**Frontrunnable Threshold**: Score ≥ 50 points

## 🛡️ Risk Analysis

### Token Risk Indicators
- **Age Analysis**: New tokens (< 1 hour) flagged as high risk
- **Authority Status**: Mint/freeze authority revocation status
- **Bonding Curve**: Pump.fun bonding curve detection  
- **Liquidity**: Pool size and trading volume analysis
- **Holder Distribution**: Concentration risk assessment

### Risk Levels
- 🟢 **LOW**: Established tokens with revoked authorities
- 🟡 **MEDIUM**: Some risk factors present
- 🔴 **HIGH**: Multiple risk indicators, very new tokens

## 📊 Performance Features

### Speed Optimizations
- **Timeout Protection**: 2-second timeout on API calls
- **Caching System**: Token metadata cached to reduce API calls
- **Async Processing**: Concurrent transaction processing
- **WebSocket Priority**: Real-time events over polling

### Statistics Tracking
- Total transactions monitored
- BUY/SELL/SWAP breakdown
- SOL volume traded
- Frontrunning opportunities detected
- Success rate metrics

## 🔧 Advanced Configuration

### Custom DEX Detection
Add new DEX programs in `config.py`:
```python
KNOWN_DEX_PROGRAMS = {
    'YOUR_DEX_PROGRAM_ID': 'Your DEX Name',
    # ... existing DEXes
}
```

### Token Analysis Tuning
Modify risk thresholds in `token_analyzer.py`:
```python
# Age thresholds
VERY_NEW_THRESHOLD = 3600  # 1 hour
NEW_THRESHOLD = 86400      # 24 hours

# Risk score weights
AGE_WEIGHT = 0.3
AUTHORITY_WEIGHT = 0.4
LIQUIDITY_WEIGHT = 0.3
```

## 🚨 Special Alerts

### Whale Detection
```
🐋 WHALE ALERT! Large transaction: 50.25 SOL
```

### New Token Detection
```
🆕 VERY NEW TOKEN! Age: 15 minutes
```

### Pump.fun Detection
```
🎯 PUMP.FUN TOKEN DETECTED!
```

### High Risk Warning
```
⚠️ HIGH RISK TOKEN DETECTED!
```

## 📝 CSV Logging

Transactions are automatically logged to `wallet_alerts.csv` with columns:
- Timestamp
- Transaction Signature  
- DEX Used
- Swap Type (BUY/SELL/SWAP)
- SOL Amount
- Token Details
- Risk Analysis Results

## ❗ Important Notes

### Responsible Usage
- This tool is for **educational and analytical purposes**
- **Never** use for market manipulation or illegal activities
- Consider the **ethics** of frontrunning in DeFi
- **Respect** trading community and fair practices

### Performance Considerations
- High-frequency monitoring may hit RPC rate limits
- Use premium RPC endpoints for better performance
- Monitor system resources during intensive scanning
- Consider network latency for frontrunning timing

### Security
- **Never** commit private keys to version control
- Use **environment variables** for sensitive configuration
- **Validate** all external data inputs
- **Monitor** for unusual activity patterns

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This software is provided for educational and research purposes only. The authors are not responsible for any financial losses, legal issues, or other consequences arising from the use of this software. 

**Cryptocurrency trading involves significant risk. Never invest more than you can afford to lose.**

## 🆘 Support

For questions, issues, or contributions:
- 📧 Create an issue in this repository
- 💬 Join the discussion in the Issues section
- 🔄 Submit pull requests for improvements

---

**Happy Monitoring! 🚀**

*Built with ❤️ for the Solana community*