"""
Abstract base class for exchange adapters.

This module defines the common interface that all exchange adapters must implement
to work with the StatArb trading system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional
import pandas as pd


class ExchangeAdapter(ABC):
    """
    Abstract base class for exchange adapters.

    All exchange implementations (ccxt-based, Hyperliquid, etc.) must inherit
    from this class and implement all abstract methods.
    """

    def __init__(self, testnet: bool = False):
        """
        Initialize the exchange adapter.

        Parameters:
        -----------
        testnet : bool
            Whether to use testnet/sandbox mode
        """
        self.testnet = testnet
        self._connected = False

    @property
    def is_connected(self) -> bool:
        """Check if the adapter is connected to the exchange."""
        return self._connected

    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = '1d',
        limit: int = 100
    ) -> pd.DataFrame:
        """
        Fetch historical OHLCV (candlestick) data.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT')
        timeframe : str
            Candlestick timeframe (e.g., '1m', '5m', '1h', '1d')
        limit : int
            Maximum number of candles to fetch

        Returns:
        --------
        pd.DataFrame
            DataFrame with columns: timestamp (index), open, high, low, close, volume
        """
        pass

    @abstractmethod
    def fetch_ticker(self, symbol: str) -> Dict:
        """
        Fetch current ticker data for a symbol.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT')

        Returns:
        --------
        dict
            Dictionary containing at minimum {'last': float} with the last price
        """
        pass

    @abstractmethod
    def fetch_balance(self) -> Dict:
        """
        Fetch account balance.

        Returns:
        --------
        dict
            Dictionary in format {'total': {'USDT': amount, ...}, 'free': {...}, 'used': {...}}
        """
        pass

    @abstractmethod
    def create_market_buy_order(self, symbol: str, amount: float) -> Dict:
        """
        Create a market buy order.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT')
        amount : float
            Amount to buy (in base currency)

        Returns:
        --------
        dict
            Order response containing order id and status
        """
        pass

    @abstractmethod
    def create_market_sell_order(self, symbol: str, amount: float) -> Dict:
        """
        Create a market sell order.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT')
        amount : float
            Amount to sell (in base currency)

        Returns:
        --------
        dict
            Order response containing order id and status
        """
        pass

    def _handle_error(self, error: Exception, operation: str) -> None:
        """
        Handle and log errors from exchange operations.

        Parameters:
        -----------
        error : Exception
            The exception that occurred
        operation : str
            Description of the operation that failed
        """
        error_msg = f"Exchange error during {operation}: {str(error)}"
        print(error_msg)
        raise ExchangeError(error_msg) from error


class ExchangeError(Exception):
    """Custom exception for exchange-related errors."""
    pass


class InsufficientBalanceError(ExchangeError):
    """Raised when there's insufficient balance for an operation."""
    pass


class OrderError(ExchangeError):
    """Raised when an order fails to execute."""
    pass


class ConnectionError(ExchangeError):
    """Raised when connection to the exchange fails."""
    pass
