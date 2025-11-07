from __future__ import annotations

from typing import Tuple, Optional

from web3 import AsyncWeb3


UNISWAP_V2_FACTORY_ABI = [
	{
		"inputs": [
			{"internalType": "address", "name": "tokenA", "type": "address"},
			{"internalType": "address", "name": "tokenB", "type": "address"},
		],
		"name": "getPair",
		"outputs": [{"internalType": "address", "name": "pair", "type": "address"}],
		"stateMutability": "view",
		"type": "function",
	},
]

UNISWAP_V2_PAIR_ABI = [
	{
		"inputs": [],
		"name": "getReserves",
		"outputs": [
			{"internalType": "uint112", "name": "reserve0", "type": "uint112"},
			{"internalType": "uint112", "name": "reserve1", "type": "uint112"},
			{"internalType": "uint32", "name": "blockTimestampLast", "type": "uint32"},
		],
		"stateMutability": "view",
		"type": "function",
	},
	{"inputs": [], "name": "token0", "outputs": [{"internalType": "address", "name": "", "type": "address"}], "stateMutability": "view", "type": "function"},
	{"inputs": [], "name": "token1", "outputs": [{"internalType": "address", "name": "", "type": "address"}], "stateMutability": "view", "type": "function"},
]


class UniswapV2Dex:
	def __init__(self, w3: AsyncWeb3, name: str, factory_address: str, fee_bps: int = 30):
		self.name = name
		self._w3 = w3
		self._factory = w3.eth.contract(address=factory_address, abi=UNISWAP_V2_FACTORY_ABI)
		self._fee_bps = fee_bps

	async def _get_pair_and_reserves(self, token_in: str, token_out: str) -> Optional[Tuple[int, int, bool]]:
		pair = await self._factory.functions.getPair(token_in, token_out).call()
		if int(pair, 16) == 0:
			return None
		pair_contract = self._w3.eth.contract(address=pair, abi=UNISWAP_V2_PAIR_ABI)
		t0 = await pair_contract.functions.token0().call()
		res = await pair_contract.functions.getReserves().call()
		reserve0, reserve1 = int(res[0]), int(res[1])
		# returns reserves in (reserveIn, reserveOut, inverted?) order
		if t0.lower() == token_in.lower():
			return (reserve0, reserve1, False)
		else:
			return (reserve1, reserve0, True)

	@staticmethod
	def _get_amount_out(amount_in: int, reserve_in: int, reserve_out: int, fee_bps: int) -> int:
		# Uniswap V2 formula with fee
		amount_in_with_fee = amount_in * (10000 - fee_bps)
		numerator = amount_in_with_fee * reserve_out
		denominator = reserve_in * 10000 + amount_in_with_fee
		return numerator // denominator if denominator > 0 else 0

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		reserves = await self._get_pair_and_reserves(sell_token, buy_token)
		if not reserves:
			return (0, 0, {"reason": "NO_POOL"})
		reserve_in, reserve_out, inverted = reserves
		amount_out = self._get_amount_out(sell_amount_wei, reserve_in, reserve_out, self._fee_bps)
		gas_price = await self._w3.eth.gas_price
		# rough gas limit estimate for single-hop v2 swap
		gas_limit = 150000
		return (amount_out, gas_price * gas_limit, {"reserve_in": reserve_in, "reserve_out": reserve_out, "inverted": inverted}) 