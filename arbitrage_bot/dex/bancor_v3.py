from __future__ import annotations

from typing import Tuple
from web3 import AsyncWeb3

BANCOR_INFO_ABI = [
	{"name": "rateByPath", "type": "function", "stateMutability": "view", "inputs": [
		{"name": "path", "type": "address[]"},
		{"name": "amount", "type": "uint256"}
	], "outputs": [{"name": "returnAmount", "type": "uint256"}]}
]


class BancorV3Dex:
	def __init__(self, w3: AsyncWeb3, name: str, info: str):
		self.name = name
		self._w3 = w3
		self._info = w3.eth.contract(address=info, abi=BANCOR_INFO_ABI)

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		path = [sell_token, buy_token]
		out = await self._info.functions.rateByPath(path, sell_amount_wei).call()
		gas_price = await self._w3.eth.gas_price
		return (int(out), gas_price * 220000, {}) 