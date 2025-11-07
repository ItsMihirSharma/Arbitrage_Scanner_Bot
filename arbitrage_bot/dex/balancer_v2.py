from __future__ import annotations

from typing import Tuple
from web3 import AsyncWeb3

BALANCER_VAULT_ABI = [
	{"name": "querySwap", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "singleSwap", "type": "tuple", "components": [
			{"name": "poolId", "type": "bytes32"},
			{"name": "kind", "type": "uint8"},
			{"name": "assetIn", "type": "address"},
			{"name": "assetOut", "type": "address"},
			{"name": "amount", "type": "uint256"},
			{"name": "userData", "type": "bytes"}
		]},
		{"name": "funds", "type": "tuple", "components": [
			{"name": "sender", "type": "address"},
			{"name": "fromInternalBalance", "type": "bool"},
			{"name": "recipient", "type": "address"},
			{"name": "toInternalBalance", "type": "bool"}
		]}
	], "outputs": [{"name": "amountCalculated", "type": "int256"}]},
]


class BalancerV2Dex:
	def __init__(self, w3: AsyncWeb3, name: str, vault: str, pool_id: str):
		self.name = name
		self._w3 = w3
		self._vault = w3.eth.contract(address=vault, abi=BALANCER_VAULT_ABI)
		self._pool_id = pool_id

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		single_swap = (self._pool_id, 0, sell_token, buy_token, sell_amount_wei, b"")
		funds = ("0x0000000000000000000000000000000000000000", False, "0x0000000000000000000000000000000000000000", False)
		amount_out = await self._vault.functions.querySwap(single_swap, funds).call()
		if amount_out < 0:
			return (0, 0, {"reason": "NEGATIVE"})
		gas_price = await self._w3.eth.gas_price
		return (int(amount_out), gas_price * 300000, {"poolId": self._pool_id}) 