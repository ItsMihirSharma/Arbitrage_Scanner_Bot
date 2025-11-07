from __future__ import annotations

from typing import List, Tuple
from web3 import AsyncWeb3

MULTICALL2_ADDRESS = "0x5BA1e12693Dc8F9c48aAD8770482f4739bEeD696"  # Mainnet

MULTICALL2_ABI = [
	{
		"inputs": [
			{
				"components": [
					{"internalType": "bool", "name": "allowFailure", "type": "bool"},
					{"internalType": "address", "name": "target", "type": "address"},
					{"internalType": "bytes", "name": "callData", "type": "bytes"},
				],
				"internalType": "struct Multicall2.Call[]",
				"name": "calls",
				"type": "tuple[]",
			}
		],
		"name": "tryAggregate",
		"outputs": [
			{
				"components": [
					{"internalType": "bool", "name": "success", "type": "bool"},
					{"internalType": "bytes", "name": "returnData", "type": "bytes"},
				],
				"internalType": "struct Multicall2.Result[]",
				"name": "returnData",
				"type": "tuple[]",
			}
		],
		"stateMutability": "nonpayable",
		"type": "function",
	}
]


async def multicall_try_aggregate(w3: AsyncWeb3, calls: List[Tuple[str, bytes]], allow_failure: bool = True) -> List[Tuple[bool, bytes]]:
	contract = w3.eth.contract(address=MULTICALL2_ADDRESS, abi=MULTICALL2_ABI)
	mc_calls = [(allow_failure, target, data) for target, data in calls]
	res = await contract.functions.tryAggregate(allow_failure, mc_calls).call()
	return [(bool(success), data) for success, data in res] 