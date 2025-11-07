from __future__ import annotations

import asyncio
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple
from datetime import datetime

from rich.table import Table
from rich.console import Console

from .config import Settings
from .tokens import get_token
from .rpc import get_async_web3
from .dex.uniswap_v2 import UniswapV2Dex
from .dex.uniswap_v3 import UniswapV3Dex
from .dex.curve import CurveDex
from .dex.balancer_v2 import BalancerV2Dex
from .dex.kyber_elastic import KyberElasticDex
from .dex.dodo import DodoDex
from .dex.bancor_v3 import BancorV3Dex


console = Console()


@dataclass(frozen=True)
class Pair:
	base_symbol: str
	quote_symbol: str

	def as_tuple(self) -> Tuple[str, str]:
		return (self.base_symbol, self.quote_symbol)


@dataclass
class DexQuote:
	dex: str
	pair: Pair
	trade_size_quote_units: float
	sell_amount_wei: int
	buy_amount_wei: int
	gas_fee_wei: int
	raw: dict


def _to_wei(amount: float, decimals: int) -> int:
	return int(amount * (10 ** decimals))


def _format_decimal(amount_wei: int, decimals: int) -> float:
	return amount_wei / float(10 ** decimals)


def _price_quote_per_base(sell_amount_wei: int, buy_amount_wei: int, quote_decimals: int, base_decimals: int) -> float:
	if buy_amount_wei == 0:
		return 0.0
	return (sell_amount_wei / buy_amount_wei) * (10 ** (base_decimals - quote_decimals))


async def fetch_dex_quote(
	connector,
	pair: Pair,
	trade_size_quote_units: float,
	chain_id: int,
) -> DexQuote | None:
	from .tokens import get_token
	base = get_token(pair.base_symbol, chain_id)
	quote = get_token(pair.quote_symbol, chain_id)
	sell_amount_wei = _to_wei(trade_size_quote_units, quote.decimals)
	try:
		amount_out, gas_fee_wei, raw = await connector.get_quote(sell_token=quote.address, buy_token=base.address, sell_amount_wei=sell_amount_wei)
		return DexQuote(dex=connector.name, pair=pair, trade_size_quote_units=trade_size_quote_units, sell_amount_wei=sell_amount_wei, buy_amount_wei=amount_out, gas_fee_wei=gas_fee_wei, raw=raw)
	except Exception:
		return None


async def _get_eth_price_in_quote(w3, chain_id: int, quote_symbol: str) -> float:
	"""Return quote units per 1 ETH (WETH)."""
	weth = get_token("WETH", chain_id)
	quote = get_token(quote_symbol, chain_id)
	# Use Uniswap V3 quoter single 1 ETH
	quoter = UniswapV3Dex(w3, name="Uniswap_V3", quoter_address="0x61fFE014bA17989E743c5F6cB21bF9697530B21e", fee_tiers=[500, 3000])
	amount_out, _, _ = await quoter.get_quote(sell_token=weth.address, buy_token=quote.address, sell_amount_wei=10 ** weth.decimals)
	return _format_decimal(amount_out, quote.decimals)


async def scan_once(settings: Settings, pairs: List[Pair]) -> List[dict]:
	"""Module 1: Price Collection (async, parallel). Module 2: Opportunity Filtering.
	Returns a list of net-profitable opportunities."""
	all_opps: List[dict] = []
	w3 = get_async_web3(settings.rpc_url)
	connectors = []
	# Core
	connectors.append(UniswapV3Dex(w3, name="Uniswap_V3", quoter_address="0x61fFE014bA17989E743c5F6cB21bF9697530B21e", fee_tiers=[500, 3000]))
	# Uniswap V2 clone connectors use chain-specific factories if provided
	if settings.uni_v2_factory:
		connectors.append(UniswapV2Dex(w3, name="Uniswap_V2", factory_address=settings.uni_v2_factory, fee_bps=30))
	if settings.sushi_v2_factory:
		connectors.append(UniswapV2Dex(w3, name="SushiSwap", factory_address=settings.sushi_v2_factory, fee_bps=30))
	# ShibaSwap (V2 clone)
	if settings.shibaswap_factory:
		connectors.append(UniswapV2Dex(w3, name="ShibaSwap", factory_address=settings.shibaswap_factory, fee_bps=30))
	# Curve pools (config: symbol -> {address,i,j})
	for label, meta in settings.curve_pools.items():
		connectors.append(CurveDex(w3, name=f"Curve:{label}", pool_address=meta["address"], i=int(meta["i"]), j=int(meta["j"])) )
	# Balancer pools (config: label -> {vault,poolId})
	for label, meta in settings.balancer_pools.items():
		connectors.append(BalancerV2Dex(w3, name=f"Balancer:{label}", vault=meta["vault"], pool_id=meta["poolId"]))
	# Kyber Elastic
	if settings.kyber_quoter:
		connectors.append(KyberElasticDex(w3, name="Kyber_Elastic", quoter=settings.kyber_quoter, fee_tiers=settings.kyber_fee_tiers))
	# DODO pools (label -> {pool, base, quote})
	for label, meta in settings.dodo_pools.items():
		connectors.append(DodoDex(w3, name=f"DODO:{label}", pool=meta["pool"], base_token=meta["base"], quote_token=meta["quote"]))
	# Bancor v3
	if settings.bancor_info:
		connectors.append(BancorV3Dex(w3, name="Bancor_V3", info=settings.bancor_info))

	gas_price = await w3.eth.gas_price
	eth_price_cache: Dict[str, float] = {}
	# Adjust overhead for L2
	flash_overhead_gas = 150000 if settings.chain_id == 42161 else 300000

	for pair in pairs:
		try:
			base = get_token(pair.base_symbol, settings.chain_id)
			quote = get_token(pair.quote_symbol, settings.chain_id)
		except Exception as e:
			console.print(f"Skipping pair {pair.base_symbol}/{pair.quote_symbol}: {e}", style="yellow")
			continue
		if quote.symbol not in eth_price_cache:
			try:
				eth_price_cache[quote.symbol] = await _get_eth_price_in_quote(w3, settings.chain_id, quote.symbol)
			except Exception:
				eth_price_cache[quote.symbol] = 0.0
		for size in settings.trade_sizes:
			jobs = [fetch_dex_quote(c, pair, size, settings.chain_id) for c in connectors]
			size_quotes = [q for q in await asyncio.gather(*jobs) if q is not None]
			# Build opportunities with normalized prices and net profit
			for i in range(len(size_quotes)):
				for j in range(len(size_quotes)):
					if i == j:
						continue
					buy_leg = size_quotes[i]
					sell_leg = size_quotes[j]
					if buy_leg.buy_amount_wei == 0 or sell_leg.buy_amount_wei == 0:
						continue
					price_buy = _price_quote_per_base(buy_leg.sell_amount_wei, buy_leg.buy_amount_wei, quote.decimals, base.decimals)
					price_sell = _price_quote_per_base(sell_leg.sell_amount_wei, sell_leg.buy_amount_wei, quote.decimals, base.decimals)
					# gross in quote units
					base_bought_wei = buy_leg.buy_amount_wei
					gross_quote_return_wei = int(base_bought_wei * price_sell * (10 ** (quote.decimals - base.decimals)))
					# costs
					flash_fee_wei = int(buy_leg.sell_amount_wei * settings.flash_loan_fee_bps / 10_000)
					total_gas_wei = buy_leg.gas_fee_wei + sell_leg.gas_fee_wei + flash_overhead_gas * gas_price
					# Convert gas to quote units using ETH->quote price
					eth_px = eth_price_cache.get(quote.symbol, 0.0)
					gas_quote_units = (total_gas_wei / 1e18) * eth_px if eth_px > 0 else 0.0
					profit_quote_units = _format_decimal(gross_quote_return_wei - buy_leg.sell_amount_wei, quote.decimals)
					real_profit_quote_units = profit_quote_units - _format_decimal(flash_fee_wei, quote.decimals) - gas_quote_units
					profit_margin_bps = int( (real_profit_quote_units / max(1e-12, profit_quote_units)) * 10_000 ) if profit_quote_units > 0 else 0
					if real_profit_quote_units > 0 and profit_margin_bps >= settings.min_profit_margin_bps:
						all_opps.append(
							{
								"pair": f"{pair.base_symbol}/{pair.quote_symbol}",
								"size": size,
								"buy_on": buy_leg.dex,
								"sell_on": sell_leg.dex,
								"price_buy": price_buy,
								"price_sell": price_sell,
								"profit_quote_units": profit_quote_units,
								"fees_quote_units": _format_decimal(flash_fee_wei, quote.decimals) + gas_quote_units,
								"net_profit_quote_units": real_profit_quote_units,
								"profit_margin_bps": profit_margin_bps,
							}
						)
	return all_opps


async def continuous_scan(settings: Settings, pairs: List[Pair]) -> None:
	if not settings.rpc_url:
		raise RuntimeError("RPC_URL is required for direct DEX mode")
	try:
		while True:
			console.print("Mode: DIRECT-DEX", style="dim")
			# Module 1 + 2: collect quotes, compute costs, filter by net and margin
			opps = await scan_once(settings, pairs)
			if opps:
				# Module 3: Best Trade Selection
				opps_sorted = sorted(opps, key=lambda x: x["net_profit_quote_units"], reverse=True)
				best = opps_sorted[0]
				# Present table of candidates
				table = Table(title="Arbitrage Opportunities")
				table.add_column("Pair")
				table.add_column("Size")
				table.add_column("Buy On")
				table.add_column("Sell On")
				table.add_column("Buy Px (Q/Base)")
				table.add_column("Sell Px (Q/Base)")
				table.add_column("Profit (Quote)")
				table.add_column("Fees (Quote)")
				table.add_column("Net Profit (Quote)")
				table.add_column("Margin (bps)")
				for o in sorted(opps, key=lambda x: x["net_profit_quote_units"], reverse=True):
					table.add_row(
						o["pair"], f"{o['size']}", o["buy_on"], o["sell_on"], f"{o['price_buy']:.6f}", f"{o['price_sell']:.6f}", f"{o['profit_quote_units']:.6f}", f"{o['fees_quote_units']:.6f}", f"{o['net_profit_quote_units']:.6f}", f"{o['profit_margin_bps']}"
					)
				console.print(table)
				# Module 4: Smart Contract Execution (guarded)
				if settings.execute and best["net_profit_quote_units"] >= settings.min_profit_quote:
					if best["buy_on"] in ("Uniswap_V2", "SushiSwap", "Uniswap_V3") and best["sell_on"] in ("Uniswap_V2", "SushiSwap", "Uniswap_V3"):
						try:
							from .executor import execute_best_opportunity, DexQuote
							from .rpc import get_async_web3
							w3 = get_async_web3(settings.rpc_url)
							pair_parts = best["pair"].split("/")
							pair = Pair(base_symbol=pair_parts[0], quote_symbol=pair_parts[1])
							quote_decimals = get_token(pair.quote_symbol, settings.chain_id).decimals
							amount_in_wei = _to_wei(float(best["size"]), quote_decimals)
							buy_dq = DexQuote(dex=best["buy_on"], pair=pair, trade_size_quote_units=float(best["size"]), sell_amount_wei=amount_in_wei, buy_amount_wei=0, gas_fee_wei=0, raw={})
							sell_dq = DexQuote(dex=best["sell_on"], pair=pair, trade_size_quote_units=float(best["size"]), sell_amount_wei=0, buy_amount_wei=0, gas_fee_wei=0, raw={})
							tx_hash = await execute_best_opportunity(w3, settings, pair, buy_dq, sell_dq, amount_in_wei)
							console.print(f"Submitted execution tx: {tx_hash}")
						except Exception as e:
							console.print(f"Execution failed: {e}", style="red")
			else:
				console.print(f"[{datetime.utcnow().isoformat()}Z] No opportunities; scanning again...", style="dim")
			await asyncio.sleep(settings.poll_interval)
	finally:
		pass 