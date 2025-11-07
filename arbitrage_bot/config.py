import os
from dataclasses import dataclass
from typing import List, Dict, Any
from dotenv import load_dotenv
import json


def _parse_csv_env(name: str, default: List[str] | None = None) -> List[str]:
	value = os.getenv(name, "")
	if not value.strip():
		return default or []
	return [item.strip() for item in value.split(",") if item.strip()]


def _parse_json_env(name: str) -> Dict[str, Any]:
	value = os.getenv(name, "").strip()
	if not value:
		return {}
	try:
		return json.loads(value)
	except Exception:
		return {}


@dataclass
class Settings:
	rpc_url: str
	chain_id: int
	dex_sources: List[str]
	flash_loan_fee_bps: int
	trade_sizes: List[float]
	poll_interval: float
	# execution config
	executor_address: str
	aave_v3_pool: str
	uni_v2_router: str
	sushi_v2_router: str
	uni_v3_router: str
	uni_v2_factory: str
	sushi_v2_factory: str
	profit_recipient: str
	min_profit_quote: float
	min_profit_margin_bps: int
	execute: bool
	private_key: str
	# optional connectors
	shibaswap_factory: str
	curve_pools: Dict[str, Any]
	balancer_pools: Dict[str, Any]
	kyber_quoter: str
	kyber_fee_tiers: List[int]
	dodo_pools: Dict[str, Any]
	bancor_info: str

	@staticmethod
	def load() -> "Settings":
		load_dotenv()
		chain_id = int(os.getenv("CHAIN_ID", "1"))
		# Defaults per chain
		if chain_id == 1:
			default_aave_pool = "0x87870Bca3F3fD6335C3F439cA44C5C54fE0F7f89"
			default_uni_v2_factory = "0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f"
			default_sushi_v2_factory = "0xC0AEe478e3658e2610c5F7A4A2E1777cE9e4f2Ac"
		elif chain_id == 42161:
			default_aave_pool = "0x794a61358D6845594F94dc1DB02A252b5b4814aD"
			default_uni_v2_factory = ""  # set via env if desired
			default_sushi_v2_factory = ""  # set via env if desired
		else:
			default_aave_pool = os.getenv("AAVE_V3_POOL", "") or ""
			default_uni_v2_factory = ""
			default_sushi_v2_factory = ""

		return Settings(
			rpc_url=os.getenv("RPC_URL", "").strip(),
			chain_id=chain_id,
			dex_sources=_parse_csv_env(
				"DEX_SOURCES",
				default=[
					"Uniswap_V3",
					"Uniswap_V2",
					"SushiSwap",
					"ShibaSwap",
					"Curve",
					"Balancer_V2",
					"Kyber_Elastic",
					"DODO",
					"Bancor_V3",
				],
			),
			flash_loan_fee_bps=int(os.getenv("FLASH_LOAN_FEE_BPS", "5")),
			trade_sizes=[float(x) for x in _parse_csv_env("TRADE_SIZES", default=["100", "500", "1000"])],
			poll_interval=float(os.getenv("POLL_INTERVAL", "5")),
			# execution config with sensible defaults
			executor_address=os.getenv("EXECUTOR_ADDRESS", ""),
			aave_v3_pool=os.getenv("AAVE_V3_POOL", default_aave_pool),
			uni_v2_router=os.getenv("UNI_V2_ROUTER", "0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"),
			sushi_v2_router=os.getenv("SUSHI_V2_ROUTER", "0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F"),
			uni_v3_router=os.getenv("UNI_V3_ROUTER", "0xE592427A0AEce92De3Edee1F18E0157C05861564"),
			uni_v2_factory=os.getenv("UNI_V2_FACTORY", default_uni_v2_factory),
			sushi_v2_factory=os.getenv("SUSHI_V2_FACTORY", default_sushi_v2_factory),
			profit_recipient=os.getenv("PROFIT_RECIPIENT", ""),
			min_profit_quote=float(os.getenv("MIN_PROFIT_QUOTE", "1")),
			min_profit_margin_bps=int(os.getenv("MIN_PROFIT_MARGIN_BPS", "300")),
			execute=os.getenv("EXECUTE", "false").lower() in ("1", "true", "yes"),
			private_key=os.getenv("KEEPER_PRIVATE_KEY", ""),
			# optional connectors
			shibaswap_factory=os.getenv("SHIBASWAP_FACTORY", "0x115934131916C8b277DD010Ee02de363c09d037c"),
			curve_pools=_parse_json_env("CURVE_POOLS_JSON"),
			balancer_pools=_parse_json_env("BALANCER_POOLS_JSON"),
			kyber_quoter=os.getenv("KYBER_QUOTER", ""),
			kyber_fee_tiers=[int(x) for x in _parse_csv_env("KYBER_FEE_TIERS", default=["100", "500", "3000"])],
			dodo_pools=_parse_json_env("DODO_POOLS_JSON"),
			bancor_info=os.getenv("BANCOR_INFO", ""),
		) 