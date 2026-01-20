"""
CCXT-based exchange adapter for Binance and Bybit.

This adapter supports spot trading on Binance and Bybit exchanges using the ccxt library.
"""

from typing import Dict, Optional
import pandas as pd
import ccxt

from .base import (
    ExchangeAdapter,
    ExchangeError,
    InsufficientBalanceError,
    OrderError,
    ConnectionError,
)


class CCXTAdapter(ExchangeAdapter):
    """
    Exchange adapter using ccxt for Binance and Bybit.

    Supports spot trading on both exchanges with unified interface.
    """

    SUPPORTED_EXCHANGES = ['binance', 'bybit']

    def __init__(
        self,
        exchange_id: str,
        api_key: Optional[str] = None,
        secret: Optional[str] = None,
        testnet: bool = False,
        market_type: str = 'spot'
    ):
        """
        Initialize the CCXT adapter.

        Parameters:
        -----------
        exchange_id : str
            Exchange identifier ('binance' or 'bybit')
        api_key : str, optional
            API key for authenticated requests
        secret : str, optional
            API secret for authenticated requests
        testnet : bool
            Whether to use testnet/sandbox mode
        market_type : str
            Market type ('spot' for this implementation)
        """
        super().__init__(testnet=testnet)

        if exchange_id.lower() not in self.SUPPORTED_EXCHANGES:
            raise ValueError(
                f"Unsupported exchange: {exchange_id}. "
                f"Supported: {self.SUPPORTED_EXCHANGES}"
            )

        self.exchange_id = exchange_id.lower()
        self.api_key = api_key
        self.secret = secret
        self.market_type = market_type

        self._exchange = None
        self._initialize_exchange()

    def _initialize_exchange(self) -> None:
        """Initialize the ccxt exchange instance."""
        try:
            exchange_class = getattr(ccxt, self.exchange_id)

            config = {
                'enableRateLimit': True,
                'options': {
                    'defaultType': self.market_type
                }
            }

            # Add API credentials if provided
            if self.api_key and self.secret:
                config['apiKey'] = self.api_key
                config['secret'] = self.secret

            # Configure testnet if enabled
            if self.testnet:
                config = self._configure_testnet(config)

            self._exchange = exchange_class(config)
            self._connected = True

            print(f"Connected to {self.exchange_id} ({'testnet' if self.testnet else 'mainnet'})")

        except Exception as e:
            self._handle_error(e, "exchange initialization")

    def _configure_testnet(self, config: Dict) -> Dict:
        """
        Configure testnet URLs for the exchange.

        Parameters:
        -----------
        config : dict
            Exchange configuration dictionary

        Returns:
        --------
        dict
            Updated configuration with testnet settings
        """
        if self.exchange_id == 'binance':
            config['options']['defaultType'] = 'spot'
            # Binance spot testnet
            config['urls'] = {
                'api': {
                    'public': 'https://testnet.binance.vision/api/v3',
                    'private': 'https://testnet.binance.vision/api/v3',
                }
            }
        elif self.exchange_id == 'bybit':
            # Bybit testnet
            config['options']['testnet'] = True

        return config

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = '1d',
        limit: int = 100
    ) -> pd.DataFrame:
        """
        Fetch historical OHLCV data.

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
            DataFrame with timestamp index and OHLCV columns
        """
        try:
            ohlcv = self._exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)

            return df

        except ccxt.BaseError as e:
            self._handle_error(e, f"fetch_ohlcv({symbol}, {timeframe})")

    def fetch_ticker(self, symbol: str) -> Dict:
        """
        Fetch current ticker data.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT')

        Returns:
        --------
        dict
            Ticker data with 'last' price
        """
        try:
            ticker = self._exchange.fetch_ticker(symbol)
            return {
                'last': ticker['last'],
                'bid': ticker.get('bid'),
                'ask': ticker.get('ask'),
                'volume': ticker.get('baseVolume'),
                'timestamp': ticker.get('timestamp')
            }

        except ccxt.BaseError as e:
            self._handle_error(e, f"fetch_ticker({symbol})")

    def fetch_balance(self) -> Dict:
        """
        Fetch account balance.

        Returns:
        --------
        dict
            Balance data with 'total', 'free', and 'used' dictionaries
        """
        if not self.api_key or not self.secret:
            raise ExchangeError("API credentials required for balance fetch")

        try:
            balance = self._exchange.fetch_balance()
            return {
                'total': balance.get('total', {}),
                'free': balance.get('free', {}),
                'used': balance.get('used', {})
            }

        except ccxt.InsufficientFunds as e:
            raise InsufficientBalanceError(str(e)) from e
        except ccxt.BaseError as e:
            self._handle_error(e, "fetch_balance")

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
            Order response
        """
        if not self.api_key or not self.secret:
            raise ExchangeError("API credentials required for trading")

        try:
            order = self._exchange.create_market_buy_order(symbol, amount)
            return {
                'id': order['id'],
                'symbol': order['symbol'],
                'side': order['side'],
                'amount': order['amount'],
                'filled': order.get('filled'),
                'status': order['status'],
                'price': order.get('average') or order.get('price'),
                'timestamp': order.get('timestamp')
            }

        except ccxt.InsufficientFunds as e:
            raise InsufficientBalanceError(str(e)) from e
        except ccxt.BaseError as e:
            raise OrderError(f"Buy order failed: {str(e)}") from e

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
            Order response
        """
        if not self.api_key or not self.secret:
            raise ExchangeError("API credentials required for trading")

        try:
            order = self._exchange.create_market_sell_order(symbol, amount)
            return {
                'id': order['id'],
                'symbol': order['symbol'],
                'side': order['side'],
                'amount': order['amount'],
                'filled': order.get('filled'),
                'status': order['status'],
                'price': order.get('average') or order.get('price'),
                'timestamp': order.get('timestamp')
            }

        except ccxt.InsufficientFunds as e:
            raise InsufficientBalanceError(str(e)) from e
        except ccxt.BaseError as e:
            raise OrderError(f"Sell order failed: {str(e)}") from e

    @property
    def exchange(self):
        """Access to the underlying ccxt exchange instance."""
        return self._exchange
