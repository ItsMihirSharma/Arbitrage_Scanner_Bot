from __future__ import annotations

from typing import Tuple, List

from web3 import AsyncWeb3


QUOTER_V2_ABI = [
	{
		"inputs": [
			{
				"components": [
					{"internalType": "address", "name": "tokenIn", "type": "address"},
					{"internalType": "address", "name": "tokenOut", "type": "address"},
					{"internalType": "uint256", "name": "amountIn", "type": "uint256"},
					{"internalType": "uint24", "name": "fee", "type": "uint24"},
					{"internalType": "uint160", "name": "sqrtPriceLimitX96", "type": "uint160"},
				],
				"internalType": "struct IQuoterV2.QuoteExactInputSingleParams",
				"name": "params",
				"type": "tuple",
			}
		],
		"name": "quoteExactInputSingle",
		"outputs": [
			{"internalType": "uint256", "name": "amountOut", "type": "uint256"},
			{"internalType": "uint160", "name": "sqrtPriceX96After", "type": "uint160"},
			{"internalType": "uint32", "name": "initializedTicksCrossed", "type": "uint32"},
			{"internalType": "uint256", "name": "gasEstimate", "type": "uint256"},
		],
		"stateMutability": "nonpayable",
		"type": "function",
	}
]


class UniswapV3Dex:
	def __init__(self, w3: AsyncWeb3, name: str, quoter_address: str, fee_tiers: List[int] | None = None):
		self.name = name
		self._w3 = w3
		self._quoter = w3.eth.contract(address=quoter_address, abi=QUOTER_V2_ABI)
		self._fee_tiers = fee_tiers or [500, 3000]

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		best_amount_out = 0
		best_fee = None
		best_gas = 0
		for fee in self._fee_tiers:
			try:
				amount_out, _, _, gas_estimate = await self._quoter.functions.quoteExactInputSingle(
					(sell_token, buy_token, sell_amount_wei, fee, 0)
				).call()
				amount_out = int(amount_out)
				if amount_out > best_amount_out:
					best_amount_out = amount_out
					best_fee = fee
					best_gas = int(gas_estimate)
			except Exception:
				continue
		gas_price = await self._w3.eth.gas_price
		gas_fee_wei = gas_price * (best_gas if best_gas > 0 else 180000)
		return (best_amount_out, gas_fee_wei, {"best_fee": best_fee, "gas_estimate": best_gas}) 