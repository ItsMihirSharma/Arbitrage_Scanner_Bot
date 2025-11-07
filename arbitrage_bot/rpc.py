from __future__ import annotations

from web3 import AsyncWeb3
from web3.providers.async_rpc import AsyncHTTPProvider

 
def get_async_web3(rpc_url: str) -> AsyncWeb3:
	if not rpc_url or not rpc_url.strip():
		raise RuntimeError("Missing RPC_URL; set it in environment or .env")
	return AsyncWeb3(AsyncHTTPProvider(rpc_url)) 