from __future__ import annotations

import time
from typing import List, Tuple

from web3 import AsyncWeb3
from web3.contract import Contract
from eth_account import Account
from eth_account.signers.local import LocalAccount

from .abi import ERC20_ABI, UNISWAP_V2_ROUTER_ABI, UNISWAP_V3_ROUTER_ABI, EXECUTOR_ABI, FLASH_PARAMS_ENCODER_ABI
from .tokens import get_token
from .config import Settings
from .scanner import DexQuote, Pair


def _deadline(seconds: int = 600) -> int:
	return int(time.time()) + seconds


async def build_operations_for_plan(
	w3: AsyncWeb3,
	settings: Settings,
	pair: Pair,
	buy_leg: DexQuote,
	sell_leg: DexQuote,
	amount_in_wei: int,
	recipient: str,
) -> List[Tuple[str, int, bytes]]:
	base = get_token(pair.base_symbol, settings.chain_id)
	quote = get_token(pair.quote_symbol, settings.chain_id)

	ops: List[Tuple[str, int, bytes]] = []

	# Approve router for quote token (for buy leg)
	if buy_leg.dex in ("Uniswap_V2", "SushiSwap"):
		router = settings.uni_v2_router if buy_leg.dex == "Uniswap_V2" else settings.sushi_v2_router
		erc20 = w3.eth.contract(address=quote.address, abi=ERC20_ABI)
		ops.append((quote.address, 0, erc20.encode_abi(fn_name="approve", args=[router, amount_in_wei])))
		# V2 swap: quote -> base
		router_c: Contract = w3.eth.contract(address=router, abi=UNISWAP_V2_ROUTER_ABI)
		path = [quote.address, base.address]
		ops.append((router, 0, router_c.encode_abi(
			fn_name="swapExactTokensForTokens",
			args=[amount_in_wei, 0, path, recipient, _deadline()]
		)))
	elif buy_leg.dex == "Uniswap_V3":
		router = settings.uni_v3_router
		fee = int(buy_leg.raw.get("best_fee") or 3000)
		# Approve
		erc20 = w3.eth.contract(address=quote.address, abi=ERC20_ABI)
		ops.append((quote.address, 0, erc20.encode_abi(fn_name="approve", args=[router, amount_in_wei])))
		# exactInputSingle params
		router_c: Contract = w3.eth.contract(address=router, abi=UNISWAP_V3_ROUTER_ABI)
		params = (quote.address, base.address, fee, recipient, _deadline(), amount_in_wei, 0, 0)
		ops.append((router, 0, router_c.encode_abi(fn_name="exactInputSingle", args=[params])))
	else:
		raise ValueError(f"Unsupported buy dex {buy_leg.dex} for execution")

	# Approve router for base token (for sell leg)
	if sell_leg.dex in ("Uniswap_V2", "SushiSwap"):
		router = settings.uni_v2_router if sell_leg.dex == "Uniswap_V2" else settings.sushi_v2_router
		# Amount of base is unknown precisely; approve max
		erc20_base = w3.eth.contract(address=base.address, abi=ERC20_ABI)
		ops.append((base.address, 0, erc20_base.encode_abi(fn_name="approve", args=[router, 2**256 - 1])))
		# V2 swap: base -> quote
		router_c: Contract = w3.eth.contract(address=router, abi=UNISWAP_V2_ROUTER_ABI)
		path = [base.address, quote.address]
		# use swapExactTokensForTokens with amountIn = entire balance pattern is tricky; we keep amountIn as 0 here and rely on path approvals? Typically you'd query balance and pass amount.
		# For simplicity, we set minOut=0 and amountIn=0 placeholder; on-chain you might wrap as a separate step to fetch balance. In practice, compute expected base_bought_wei off-chain and pass it.
		# Here use buy_leg.buy_amount_wei as amountIn for second leg
		ops.append((router, 0, router_c.encode_abi(
			fn_name="swapExactTokensForTokens",
			args=[int(buy_leg.buy_amount_wei), 0, path, recipient, _deadline()]
		)))
	elif sell_leg.dex == "Uniswap_V3":
		router = settings.uni_v3_router
		fee = int(sell_leg.raw.get("best_fee") or 3000)
		erc20_base = w3.eth.contract(address=base.address, abi=ERC20_ABI)
		ops.append((base.address, 0, erc20_base.encode_abi(fn_name="approve", args=[router, 2**256 - 1])))
		router_c: Contract = w3.eth.contract(address=router, abi=UNISWAP_V3_ROUTER_ABI)
		params = (base.address, quote.address, fee, recipient, _deadline(), int(buy_leg.buy_amount_wei), 0, 0)
		ops.append((router, 0, router_c.encode_abi(fn_name="exactInputSingle", args=[params])))
	else:
		raise ValueError(f"Unsupported sell dex {sell_leg.dex} for execution")

	return ops


async def encode_flash_params(w3: AsyncWeb3, profit_recipient: str, tokens_to_sweep: List[str], operations: List[Tuple[str, int, bytes]], min_profit_wei: int) -> bytes:
	enc = w3.eth.contract(address="0x0000000000000000000000000000000000000000", abi=FLASH_PARAMS_ENCODER_ABI)
	# types must match the tuple structure
	ops = [(op[0], op[1], op[2]) for op in operations]
	return enc.encode_abi(fn_name="_p", args=[(profit_recipient, tokens_to_sweep, ops, int(min_profit_wei))])


async def execute_best_opportunity(
	w3: AsyncWeb3,
	settings: Settings,
	pair: Pair,
	buy_leg: DexQuote,
	sell_leg: DexQuote,
	amount_in_wei: int,
) -> str:
	if not settings.executor_address:
		raise RuntimeError("Missing EXECUTOR_ADDRESS")
	if not settings.private_key:
		raise RuntimeError("Missing KEEPER_PRIVATE_KEY for transaction signing")

	operations = await build_operations_for_plan(w3, settings, pair, buy_leg, sell_leg, amount_in_wei, recipient=settings.executor_address)
	# Convert min profit from quote units to wei
	quote = get_token(pair.quote_symbol, settings.chain_id)
	min_profit_wei = int(settings.min_profit_quote * (10 ** quote.decimals))
	params = await encode_flash_params(w3, settings.profit_recipient, [ ], operations, min_profit_wei)

	executor = w3.eth.contract(address=settings.executor_address, abi=EXECUTOR_ABI)
	# Flash asset is the quote token
	quote = get_token(pair.quote_symbol, settings.chain_id)
	calldata = executor.encode_abi(
		fn_name="initiateAaveV3SimpleFlashLoan",
		args=[settings.aave_v3_pool, quote.address, int(amount_in_wei), params]
	)

	acct: LocalAccount = Account.from_key(settings.private_key)
	nonce = await w3.eth.get_transaction_count(acct.address)
	gas_price = await w3.eth.gas_price
	tx = {
		"to": settings.executor_address,
		"data": calldata,
		"value": 0,
		"nonce": nonce,
		"gasPrice": gas_price,
		"chainId": settings.chain_id,
	}
	# Estimate gas
	try:
		gas = await w3.eth.estimate_gas(tx)
		tx["gas"] = max(gas, 800000)
	except Exception:
		tx["gas"] = 1_200_000

	signed = acct.sign_transaction(tx)
	tx_hash = await w3.eth.send_raw_transaction(signed.raw_transaction)
	return tx_hash.hex() 