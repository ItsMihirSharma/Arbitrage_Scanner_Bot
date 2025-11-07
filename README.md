# ArbitrageScannerBot

A simple scanner working as DIRECT_DEX ,method that queries DEX smart contracts directly via RPC instead of using a third-party API like 0x for per-DEX prices (Uniswap, Sushi, Curve, Balancer, etc.) Finds two-leg arbitrage opportunities after covering DEX fees, gas, and flash loan fees.

## Quickstart

1. Create a python environment and install deps:

```bash
python -m venv .environment_venv && source .environment_venv/bin/activate
pip install -r requirements.txt
```

2. Configure env:


3. Run scanner (examples):

```bash

python -m arbitrage_bot.cli --pairs WETH/USDC WETH/DAI --chain 42161 --rpc-url https://arb-mainnet.g.alchemy.com/v2/YOUR_KEY

#--chain 1 is for eth mainnet
#--chain 42161 is for arbitrum mainnet
```

### Add more tokens (NB, AVAX, ARB, XRP, etc.)

Create `tokens.local.json` in the project root with addresses/decimals on mainnet. Aliases `ETH->WETH`, `BTC->WBTC` are supported automatically.

```json
{
  "AVAX": { "address": "0x2b2C81e08f1Af8835a78Bb2A90AE924ACE0eA4bE", "decimals": 18 },
  "ARB":  { "address": "0x912CE59144191C1204E64559FE8253a0e49E6548", "decimals": 18 },
  "XRP":  { "address": "0x1D2F0da169ceB9fC7d9aE1cFcdF83A9B41DdA5", "decimals": 18 },
  "NB":   { "address": "0xYourNBTokenAddress", "decimals": 18 }
}
```

Then run with pairs like:

```bash
python -m arbitrage_bot.cli --pairs \
  WETH/DAI ETH/WBTC ETH/USDC ETH/USDT DAI/USDC USDC/USDT BTC/ETH NB/USDT AVAX/USDT ARB/USDT XRP/USDT \
  --chain 1 --rpc-url https://eth-mainnet.g.alchemy.com/v2/YOUR_KEY
```

Notes:
- Program prints “Mode: DIRECT-DEX” when using RPC; otherwise it uses 0x.
- For non-native tokens (e.g., AVAX on Ethereum), ensure the token actually exists on mainnet and the address is correct. 