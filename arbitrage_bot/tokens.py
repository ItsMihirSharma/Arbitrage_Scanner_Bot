from dataclasses import dataclass
from typing import Dict
import json
import os
from pathlib import Path


@dataclass(frozen=True)
class Token:
	address: str
	symbol: str
	decimals: int


CHAIN_MAINNET = 1
CHAIN_ARBITRUM = 42161

# Ethereum mainnet tokens
MAINNET_TOKENS: Dict[str, Token] = {
	"WETH": Token(address="0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", symbol="WETH", decimals=18),
	"USDC": Token(address="0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", symbol="USDC", decimals=6),
	"DAI": Token(address="0x6B175474E89094C44Da98b954EedeAC495271d0F", symbol="DAI", decimals=18),
	"USDT": Token(address="0xdAC17F958D2ee523a2206206994597C13D831ec7", symbol="USDT", decimals=6),
	"WBTC": Token(address="0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", symbol="WBTC", decimals=8),
	"stETH": Token(address="0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84", symbol="stETH", decimals=18),
	"LINK": Token(address="0x514910771AF9Ca656af840dff83E8264EcF986CA", symbol="LINK", decimals=18),
	"UNI": Token(address="0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984", symbol="UNI", decimals=18),
	"MATIC": Token(address="0x7D1Afa7B718fb893dB30A3aBc0Cfc608AaCfeBB0", symbol="MATIC", decimals=18),
	"FRAX": Token(address="0x853d955aCEf822Db058eb8505911ED77F175b99e", symbol="FRAX", decimals=18),
	"LUSD": Token(address="0x5f98805A4E8be255a32880FDeC7F6728C6568bA0", symbol="LUSD", decimals=18),
}

# Arbitrum tokens
ARBITRUM_TOKENS: Dict[str, Token] = {
	"WETH": Token(address="0x82aF49447D8a07e3bd95BD0d56f35241523fBab1", symbol="WETH", decimals=18),
	"USDC": Token(address="0xaf88d065e77c8cC2239327C5EDb3A432268e5831", symbol="USDC", decimals=6),  # native
	"USDC.E": Token(address="0xff970a61a04b1ca14834a43f5de4533ebddb5cc8", symbol="USDC.E", decimals=6),
	"USDT": Token(address="0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9", symbol="USDT", decimals=6),
	"DAI": Token(address="0xda10009cbd5d07dd0cecc66161fc93d7c9000da1", symbol="DAI", decimals=18),
	"WBTC": Token(address="0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f", symbol="WBTC", decimals=8),
	"LINK": Token(address="0xf97f4df75117a78c1A5a0DBb814Af92458539FB4", symbol="LINK", decimals=18),
	"UNI": Token(address="0xfa7f8980b0f1E64A2062791cc3b0871572f1F7f0", symbol="UNI", decimals=18),
	"wstETH": Token(address="0x5979D7b546E38E414F7E9822514be443A4800529", symbol="wstETH", decimals=18),
	"FRAX": Token(address="0x17FC002b466eEc40DaE837Fc4bE5c67993ddBd6F", symbol="FRAX", decimals=18),
	"LUSD": Token(address="0x93b346b6bc2548da6a1e7d98e9a421b42541425b", symbol="LUSD", decimals=18),
	"ARB": Token(address="0x912CE59144191C1204E64559FE8253a0e49E6548", symbol="ARB", decimals=18),
}

ALIASES_MAINNET: Dict[str, str] = {
	"ETH": "WETH",
	"BTC": "WBTC",
}

ALIASES_ARBITRUM: Dict[str, str] = {
	"ETH": "WETH",
	"BTC": "WBTC",
	"STETH": "wstETH",
}


def _load_custom_tokens() -> Dict[str, Token]:
	file_env = os.getenv("TOKENS_FILE", "tokens.local.json")
	root = Path(__file__).resolve().parents[1]
	path = Path(file_env)
	if not path.is_absolute():
		path = root / path
	if not path.exists():
		return {}
	with open(path, "r") as f:
		data = json.load(f)
	custom: Dict[str, Token] = {}
	for sym, meta in data.items():
		addr = meta.get("address")
		dec = meta.get("decimals")
		if not addr or dec is None:
			continue
		custom[sym.upper()] = Token(address=addr, symbol=sym.upper(), decimals=int(dec))
	return custom


_CUSTOM = _load_custom_tokens()


def get_token(symbol: str, chain_id: int) -> Token:
	sym = symbol.upper()
	if chain_id == CHAIN_MAINNET:
		alias = ALIASES_MAINNET.get(sym, sym)
		if alias in _CUSTOM:
			return _CUSTOM[alias]
		tok = MAINNET_TOKENS.get(alias)
		if not tok:
			raise KeyError(f"Unknown token symbol {symbol} on mainnet")
		return tok
	elif chain_id == CHAIN_ARBITRUM:
		alias = ALIASES_ARBITRUM.get(sym, sym)
		if alias in _CUSTOM:
			return _CUSTOM[alias]
		tok = ARBITRUM_TOKENS.get(alias)
		if not tok:
			raise KeyError(f"Unknown token symbol {symbol} on Arbitrum")
		return tok
	else:
		raise ValueError(f"Unsupported chain_id {chain_id}; extend token registry for this chain") 