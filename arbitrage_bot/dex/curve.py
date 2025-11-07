from __future__ import annotations

from typing import Tuple
from web3 import AsyncWeb3, Web3

# Minimal interface common for many curve pools
CURVE_POOL_ABI = [
	{"name": "get_dy", "type": "function", "stateMutability": "view", "inputs": [
		{"name": "i", "type": "int128"},
		{"name": "j", "type": "int128"},
		{"name": "dx", "type": "uint256"}
	], "outputs": [{"name": "dy", "type": "uint256"}]}
]


class CurveDex:
	def __init__(self, w3: AsyncWeb3, name: str, pool_address: str, i: int, j: int):
		self.name = name
		self._w3 = w3
		pool_address = Web3.to_checksum_address(pool_address)
		self._pool = w3.eth.contract(address=pool_address, abi=CURVE_POOL_ABI)
		self._i = i
		self._j = j

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		# Assumes token indices align with i/j for sell/buy tokens passed via config
		dy = await self._pool.functions.get_dy(self._i, self._j, sell_amount_wei).call()
		gas_price = await self._w3.eth.gas_price
		gas_limit = 250000
		return (int(dy), gas_price * gas_limit, {"i": self._i, "j": self._j}) 