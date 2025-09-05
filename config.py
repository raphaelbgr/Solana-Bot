import os
from dotenv import load_dotenv

load_dotenv()

# Wallet to monitor
WALLET_ADDRESS = os.getenv('WALLET_ADDRESS', 'ArVL4GFMtRPJMVKoYKAAR8VQSs4sEU6i166kchZSCGv8')

# RPC Configuration
RPC_ENDPOINT = os.getenv('RPC_ENDPOINT', 'https://api.mainnet-beta.solana.com')

# WebSocket endpoint (auto-derived from RPC endpoint if not specified)
WS_ENDPOINT = os.getenv('WS_ENDPOINT', RPC_ENDPOINT.replace('https://', 'wss://').replace('http://', 'ws://'))

# Monitoring settings
POLL_INTERVAL_SECONDS = int(os.getenv('POLL_INTERVAL_SECONDS', '2'))
CSV_LOG_FILE = os.getenv('CSV_LOG_FILE', 'wallet_alerts.csv')

# Performance settings
ENABLE_TOKEN_NAMES = os.getenv('ENABLE_TOKEN_NAMES', 'true').lower() == 'true'
TOKEN_NAME_TIMEOUT = float(os.getenv('TOKEN_NAME_TIMEOUT', '2.0'))

# Known DEX program IDs for swap detection
KNOWN_DEX_PROGRAMS = {
    'JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4': 'Jupiter V6',
    'JUP4Fb2cqiRUcaTHdrPC8h2gNsA2ETXiPDD33WcGuJB': 'Jupiter V4',
    'whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc': 'Orca Whirlpool',
    '9W959DqEETiGZocYWCQPaJ6sBmUzgfxXfqGeTEdp3aQP': 'Orca V2',
    'DjVE6JNiYqPL2QXyCUUh8rNjHrbz9hXHNYt99MQ59qw1': 'Orca V1',
    '675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8': 'Raydium V4',
    'CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK': 'Raydium CPMM',
    '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwmu6P': 'Pump.fun',
    'BSfD6SHZigAfDWSjzD5Q41jw8LmKwtmjskPH9XW1mrRW': 'Pump.fun Bonding Curve',
}

# Token program IDs
TOKEN_PROGRAM_ID = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
TOKEN_2022_PROGRAM_ID = 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'

# SPL Associated Token Account Program
ASSOCIATED_TOKEN_PROGRAM_ID = 'ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL'

# System Program
SYSTEM_PROGRAM_ID = '11111111111111111111111111111111'

# Pump.fun related addresses
PUMP_FUN_PROGRAM = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwmu6P'
PUMP_FUN_BONDING_CURVE = 'BSfD6SHZigAfDWSjzD5Q41jw8LmKwtmjskPH9XW1mrRW'