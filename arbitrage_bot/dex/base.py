from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Tuple, Any


class DexConnector(Protocol):
	name: str

	async def get_quote(self, *, sell_token: str, buy_token: str, sell_amount_wei: int) -> Tuple[int, int, dict]:
		"""Return (buy_amount_wei, gas_fee_wei_estimate, raw).
		gas_fee_wei_estimate may be a coarse estimate based on gasPrice and assumed gas limit.
		"""
		... 