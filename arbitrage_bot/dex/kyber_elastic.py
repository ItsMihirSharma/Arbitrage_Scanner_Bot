from __future__ import annotations

from typing import Tuple, List
from web3 import AsyncWeb3, Web3

KYBER_QUOTER_ABI = [
	{"name": "quoteExactInputSingle", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "tokenIn", "type": "address"},
		{"name": "tokenOut", "type": "address"},
		{"name": "feeUnits", "type": "uint24"},
		{"name": "amountIn", "type": "uint256"},
		{"name": "sqrtPriceLimitX96", "type": "uint160"}
	], "outputs": [
		{"name": "amountOut", "type": "uint256"},
		{"name": "sqrtPriceX96After", "type": "uint160"},
		{"name": "initializedTicksCrossed", "type": "uint32"}
	]},
]


class KyberElasticDex:
	def __init__(self, w3: AsyncWeb3, name: str, quoter: str, fee_tiers: List[int]):
		self.name = name
		self._w3 = w3
		quoter = Web3.to_checksum_address(quoter)
		self._quoter = w3.eth.contract(address=quoter, abi=KYBER_QUOTER_ABI)
		self._fee_tiers = fee_tiers

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		best_out = 0
		best_fee = None
		for fee in self._fee_tiers:
			try:
				out, _, _ = await self._quoter.functions.quoteExactInputSingle(sell_token, buy_token, fee, sell_amount_wei, 0).call()
				if int(out) > best_out:
					best_out = int(out)
					best_fee = fee
			except Exception:
				continue
		gas_price = await self._w3.eth.gas_price
		return (best_out, gas_price * 200000, {"best_fee": best_fee}) 