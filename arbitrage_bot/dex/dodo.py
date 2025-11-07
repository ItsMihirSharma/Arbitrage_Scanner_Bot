from __future__ import annotations

from typing import Tuple
from web3 import AsyncWeb3, Web3

DODO_POOL_ABI = [
	{"name": "querySellBase", "type": "function", "stateMutability": "view", "inputs": [
		{"name": "amount", "type": "uint256"}
	], "outputs": [{"name": "receiveQuote", "type": "uint256"}]},
	{"name": "querySellQuote", "type": "function", "stateMutability": "view", "inputs": [
		{"name": "amount", "type": "uint256"}
	], "outputs": [{"name": "receiveBase", "type": "uint256"}]}
]


class DodoDex:
	def __init__(self, w3: AsyncWeb3, name: str, pool: str, base_token: str, quote_token: str):
		self.name = name
		self._w3 = w3
		pool = Web3.to_checksum_address(pool)
		base_token = Web3.to_checksum_address(base_token)
		quote_token = Web3.to_checksum_address(quote_token)
		self._pool = w3.eth.contract(address=pool, abi=DODO_POOL_ABI)
		self._base = base_token
		self._quote = quote_token

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		if sell_token.lower() == self._base.lower() and buy_token.lower() == self._quote.lower():
			out = await self._pool.functions.querySellBase(sell_amount_wei).call()
		elif sell_token.lower() == self._quote.lower() and buy_token.lower() == self._base.lower():
			out = await self._pool.functions.querySellQuote(sell_amount_wei).call()
		else:
			return (0, 0, {"reason": "WRONG_POOL"})
		gas_price = await self._w3.eth.gas_price
		return (int(out), gas_price * 200000, {}) 