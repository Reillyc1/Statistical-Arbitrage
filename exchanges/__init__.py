"""
Exchange adapters package for StatArb trading system.

This package provides unified exchange adapters for:
- Binance (spot) via ccxt
- Bybit (spot) via ccxt
- Hyperliquid (perpetual) via hyperliquid-python-sdk

Usage Examples:
---------------

Binance:
    from exchanges import CCXTAdapter
    adapter = CCXTAdapter('binance', api_key='...', secret='...')

Bybit:
    from exchanges import CCXTAdapter
    adapter = CCXTAdapter('bybit', api_key='...', secret='...')

Hyperliquid:
    from exchanges import HyperliquidAdapter
    adapter = HyperliquidAdapter(private_key='...', testnet=True)

Factory function:
    from exchanges import create_exchange_adapter
    adapter = create_exchange_adapter('binance', api_key='...', secret='...')
"""

from .base import (
    ExchangeAdapter,
    ExchangeError,
    InsufficientBalanceError,
    OrderError,
    ConnectionError,
)
from .ccxt_adapter import CCXTAdapter

# Conditional import for Hyperliquid
try:
    from .hyperliquid_adapter import HyperliquidAdapter
    HYPERLIQUID_AVAILABLE = True
except ImportError:
    HyperliquidAdapter = None
    HYPERLIQUID_AVAILABLE = False


def create_exchange_adapter(
    exchange_id: str,
    api_key: str = None,
    secret: str = None,
    private_key: str = None,
    testnet: bool = False,
    **kwargs
) -> ExchangeAdapter:
    """
    Factory function to create the appropriate exchange adapter.

    Parameters:
    -----------
    exchange_id : str
        Exchange identifier ('binance', 'bybit', or 'hyperliquid')
    api_key : str, optional
        API key for ccxt exchanges
    secret : str, optional
        API secret for ccxt exchanges
    private_key : str, optional
        Private key for Hyperliquid
    testnet : bool
        Whether to use testnet/sandbox mode
    **kwargs
        Additional arguments passed to the adapter

    Returns:
    --------
    ExchangeAdapter
        Configured exchange adapter instance

    Examples:
    ---------
    >>> adapter = create_exchange_adapter('binance', api_key='...', secret='...')
    >>> adapter = create_exchange_adapter('hyperliquid', private_key='...', testnet=True)
    """
    exchange_id = exchange_id.lower()

    if exchange_id in ('binance', 'bybit'):
        return CCXTAdapter(
            exchange_id=exchange_id,
            api_key=api_key,
            secret=secret,
            testnet=testnet,
            **kwargs
        )
    elif exchange_id == 'hyperliquid':
        if not HYPERLIQUID_AVAILABLE:
            raise ImportError(
                "Hyperliquid SDK not available. "
                "Install with: pip install hyperliquid-python-sdk"
            )
        return HyperliquidAdapter(
            private_key=private_key,
            testnet=testnet,
            **kwargs
        )
    else:
        raise ValueError(
            f"Unknown exchange: {exchange_id}. "
            f"Supported: binance, bybit, hyperliquid"
        )


__all__ = [
    # Base classes and exceptions
    'ExchangeAdapter',
    'ExchangeError',
    'InsufficientBalanceError',
    'OrderError',
    'ConnectionError',
    # Adapters
    'CCXTAdapter',
    'HyperliquidAdapter',
    # Factory
    'create_exchange_adapter',
    # Availability flags
    'HYPERLIQUID_AVAILABLE',
]
