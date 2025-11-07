import argparse
import asyncio
from typing import List

from .config import Settings
from .scanner import Pair, continuous_scan


def parse_pairs(pairs: List[str]) -> List[Pair]:
	result: List[Pair] = []
	for p in pairs:
		if "/" not in p:
			raise ValueError(f"Invalid pair '{p}', expected BASE/QUOTE")
		base, quote = p.split("/", 1)
		result.append(Pair(base_symbol=base.strip(), quote_symbol=quote.strip()))
	return result


def main() -> None:
	parser = argparse.ArgumentParser(description="Arbitrage Trading Bot Scanner (Direct DEX)")
	parser.add_argument("--pairs", nargs="+", required=True, help="Token pairs like WETH/USDC WETH/DAI")
	parser.add_argument("--chain", type=int, default=None, help="Override chain id (default env)")
	parser.add_argument("--rpc-url", type=str, default=None, help="Ethereum JSON-RPC URL (required)")
	args = parser.parse_args()

	settings = Settings.load()
	if args.chain:
		settings.chain_id = args.chain  # type: ignore
	if args.rpc_url:
		settings.rpc_url = args.rpc_url  # type: ignore
	if not settings.rpc_url:
		raise SystemExit("RPC_URL is required. Pass --rpc-url or set in .env")

	pairs = parse_pairs(args.pairs)
	asyncio.run(continuous_scan(settings, pairs))


if __name__ == "__main__":
	main() 