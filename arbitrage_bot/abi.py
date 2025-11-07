ERC20_ABI = [
	{"name": "approve", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "spender", "type": "address"}, {"name": "amount", "type": "uint256"}
	], "outputs": [{"name": "", "type": "bool"}]},
]

UNISWAP_V2_ROUTER_ABI = [
	{"name": "swapExactTokensForTokens", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "amountIn", "type": "uint256"},
		{"name": "amountOutMin", "type": "uint256"},
		{"name": "path", "type": "address[]"},
		{"name": "to", "type": "address"},
		{"name": "deadline", "type": "uint256"}
	], "outputs": [{"name": "", "type": "uint256[]"}]},
]

UNISWAP_V3_ROUTER_ABI = [
	{"name": "exactInputSingle", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "params", "type": "tuple", "components": [
			{"name": "tokenIn", "type": "address"},
			{"name": "tokenOut", "type": "address"},
			{"name": "fee", "type": "uint24"},
			{"name": "recipient", "type": "address"},
			{"name": "deadline", "type": "uint256"},
			{"name": "amountIn", "type": "uint256"},
			{"name": "amountOutMinimum", "type": "uint256"},
			{"name": "sqrtPriceLimitX96", "type": "uint160"}
		]}
	], "outputs": [{"name": "amountOut", "type": "uint256"}]},
]

EXECUTOR_ABI = [
	{"name": "initiateAaveV3SimpleFlashLoan", "type": "function", "stateMutability": "nonpayable", "inputs": [
		{"name": "pool", "type": "address"},
		{"name": "asset", "type": "address"},
		{"name": "amount", "type": "uint256"},
		{"name": "params", "type": "bytes"}
	], "outputs": []},
]

# Helper ABI to encode FlashParams via a fake function signature
FLASH_PARAMS_ENCODER_ABI = [
	{"name": "_p", "type": "function", "stateMutability": "pure", "inputs": [
		{"name": "flashParams", "type": "tuple", "components": [
			{"name": "profitRecipient", "type": "address"},
			{"name": "tokensToSweep", "type": "address[]"},
			{"name": "operations", "type": "tuple[]", "components": [
				{"name": "target", "type": "address"},
				{"name": "value", "type": "uint256"},
				{"name": "data", "type": "bytes"}
			]},
			{"name": "minProfit", "type": "uint256"}
		]}
	], "outputs": []},
] 