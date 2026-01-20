"""
Hyperliquid exchange adapter.

This adapter supports perpetual trading on Hyperliquid using the hyperliquid-python-sdk.
Note: Hyperliquid is perpetual-only (no spot trading available).
"""

from typing import Dict, Optional, List
import pandas as pd
import time

from .base import (
    ExchangeAdapter,
    ExchangeError,
    InsufficientBalanceError,
    OrderError,
    ConnectionError,
)

try:
    from hyperliquid.info import Info
    from hyperliquid.exchange import Exchange
    from hyperliquid.utils import constants
    HYPERLIQUID_AVAILABLE = True
except ImportError:
    HYPERLIQUID_AVAILABLE = False


class HyperliquidAdapter(ExchangeAdapter):
    """
    Exchange adapter for Hyperliquid perpetual trading.

    Uses wallet-based authentication (Ethereum private key).
    Hyperliquid uses different symbol format: 'BTC' instead of 'BTC/USDT'.
    All positions are perpetual contracts with configurable leverage.
    """

    def __init__(
        self,
        private_key: Optional[str] = None,
        testnet: bool = True,
        leverage: int = 1
    ):
        """
        Initialize the Hyperliquid adapter.

        Parameters:
        -----------
        private_key : str, optional
            Ethereum private key for wallet authentication
            Required for trading, optional for data fetching
        testnet : bool
            Whether to use testnet (default: True for safety)
        leverage : int
            Leverage to use for positions (default: 1 for delta-neutral)
        """
        if not HYPERLIQUID_AVAILABLE:
            raise ImportError(
                "hyperliquid-python-sdk not installed. "
                "Install with: pip install hyperliquid-python-sdk"
            )

        super().__init__(testnet=testnet)

        self.private_key = private_key
        self.leverage = leverage

        self._info = None
        self._exchange = None
        self._wallet_address = None
        self._asset_map = {}

        self._initialize()

    def _initialize(self) -> None:
        """Initialize connection to Hyperliquid."""
        try:
            # Determine base URL
            base_url = (
                constants.TESTNET_API_URL if self.testnet
                else constants.MAINNET_API_URL
            )

            # Initialize info client (read-only, no auth needed)
            self._info = Info(base_url, skip_ws=True)

            # Initialize exchange client if private key provided
            if self.private_key:
                self._exchange = Exchange(
                    self.private_key,
                    base_url,
                    account_address=None  # Use default wallet address
                )
                # Get wallet address from the exchange
                self._wallet_address = self._exchange.wallet.address

            # Build asset map for symbol conversion
            self._build_asset_map()

            self._connected = True
            mode = 'testnet' if self.testnet else 'mainnet'
            print(f"Connected to Hyperliquid ({mode})")

            if self._wallet_address:
                print(f"Wallet: {self._wallet_address[:10]}...{self._wallet_address[-6:]}")

        except Exception as e:
            self._handle_error(e, "Hyperliquid initialization")

    def _build_asset_map(self) -> None:
        """Build mapping between symbols and asset indices."""
        try:
            meta = self._info.meta()
            for idx, asset_info in enumerate(meta['universe']):
                symbol = asset_info['name']  # e.g., 'BTC', 'ETH'
                self._asset_map[symbol] = idx
                # Also map with /USDT suffix for compatibility
                self._asset_map[f"{symbol}/USDT"] = idx
        except Exception as e:
            print(f"Warning: Could not build asset map: {e}")

    def _normalize_symbol(self, symbol: str) -> str:
        """
        Convert symbol to Hyperliquid format.

        Parameters:
        -----------
        symbol : str
            Symbol in any format (e.g., 'BTC/USDT', 'BTC-PERP', 'BTC')

        Returns:
        --------
        str
            Symbol in Hyperliquid format (e.g., 'BTC')
        """
        # Remove common suffixes
        normalized = symbol.upper()
        for suffix in ['/USDT', '/USD', '-PERP', '-USD', '-USDT']:
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)]
        return normalized

    def _symbol_to_ccxt_format(self, symbol: str) -> str:
        """Convert Hyperliquid symbol back to ccxt format."""
        return f"{symbol}/USDT"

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
            Trading pair symbol (e.g., 'BTC/USDT' or 'BTC')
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
            hl_symbol = self._normalize_symbol(symbol)

            # Convert timeframe to Hyperliquid format
            interval = self._convert_timeframe(timeframe)

            # Calculate start time
            now_ms = int(time.time() * 1000)
            interval_ms = self._timeframe_to_ms(timeframe)
            start_time = now_ms - (limit * interval_ms)

            # Fetch candles
            candles = self._info.candles_snapshot(
                coin=hl_symbol,
                interval=interval,
                startTime=start_time,
                endTime=now_ms
            )

            if not candles:
                return pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])

            # Convert to DataFrame
            df = pd.DataFrame(candles)

            # Rename columns to standard format
            df = df.rename(columns={
                't': 'timestamp',
                'o': 'open',
                'h': 'high',
                'l': 'low',
                'c': 'close',
                'v': 'volume'
            })

            # Convert timestamp and set as index
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)

            # Convert string values to float
            for col in ['open', 'high', 'low', 'close', 'volume']:
                if col in df.columns:
                    df[col] = df[col].astype(float)

            # Limit results
            return df.tail(limit)

        except Exception as e:
            self._handle_error(e, f"fetch_ohlcv({symbol}, {timeframe})")

    def _convert_timeframe(self, timeframe: str) -> str:
        """Convert standard timeframe to Hyperliquid format."""
        mapping = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w'
        }
        return mapping.get(timeframe, '1h')

    def _timeframe_to_ms(self, timeframe: str) -> int:
        """Convert timeframe to milliseconds."""
        mapping = {
            '1m': 60 * 1000,
            '5m': 5 * 60 * 1000,
            '15m': 15 * 60 * 1000,
            '30m': 30 * 60 * 1000,
            '1h': 60 * 60 * 1000,
            '4h': 4 * 60 * 60 * 1000,
            '1d': 24 * 60 * 60 * 1000,
            '1w': 7 * 24 * 60 * 60 * 1000
        }
        return mapping.get(timeframe, 60 * 60 * 1000)

    def fetch_ticker(self, symbol: str) -> Dict:
        """
        Fetch current ticker data.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT' or 'BTC')

        Returns:
        --------
        dict
            Ticker data with 'last' price
        """
        try:
            hl_symbol = self._normalize_symbol(symbol)

            # Get all mids (mark prices)
            all_mids = self._info.all_mids()

            if hl_symbol not in all_mids:
                raise ExchangeError(f"Symbol {hl_symbol} not found on Hyperliquid")

            mid_price = float(all_mids[hl_symbol])

            return {
                'last': mid_price,
                'bid': None,  # Not directly available from all_mids
                'ask': None,
                'volume': None,
                'timestamp': int(time.time() * 1000)
            }

        except Exception as e:
            if 'not found' in str(e).lower():
                raise
            self._handle_error(e, f"fetch_ticker({symbol})")

    def fetch_balance(self) -> Dict:
        """
        Fetch account balance.

        Returns:
        --------
        dict
            Balance data with 'total', 'free', and 'used' dictionaries
        """
        if not self._wallet_address:
            raise ExchangeError("Private key required for balance fetch")

        try:
            # Get user state (includes balances and positions)
            user_state = self._info.user_state(self._wallet_address)

            # Extract margin summary
            margin_summary = user_state.get('marginSummary', {})
            account_value = float(margin_summary.get('accountValue', 0))
            total_margin_used = float(margin_summary.get('totalMarginUsed', 0))

            # Cross margin info
            cross_margin = user_state.get('crossMarginSummary', {})
            free_margin = float(cross_margin.get('accountValue', account_value)) - total_margin_used

            return {
                'total': {'USDT': account_value, 'USD': account_value},
                'free': {'USDT': max(0, free_margin), 'USD': max(0, free_margin)},
                'used': {'USDT': total_margin_used, 'USD': total_margin_used}
            }

        except Exception as e:
            self._handle_error(e, "fetch_balance")

    def create_market_buy_order(self, symbol: str, amount: float) -> Dict:
        """
        Create a market buy order (long position).

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT' or 'BTC')
        amount : float
            Amount to buy (in base currency, e.g., BTC)

        Returns:
        --------
        dict
            Order response
        """
        return self._create_order(symbol, amount, is_buy=True)

    def create_market_sell_order(self, symbol: str, amount: float) -> Dict:
        """
        Create a market sell order (short position).

        Parameters:
        -----------
        symbol : str
            Trading pair symbol (e.g., 'BTC/USDT' or 'BTC')
        amount : float
            Amount to sell (in base currency, e.g., BTC)

        Returns:
        --------
        dict
            Order response
        """
        return self._create_order(symbol, amount, is_buy=False)

    def _create_order(self, symbol: str, amount: float, is_buy: bool) -> Dict:
        """
        Internal method to create orders.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol
        amount : float
            Order amount
        is_buy : bool
            True for buy/long, False for sell/short

        Returns:
        --------
        dict
            Order response
        """
        if not self._exchange:
            raise ExchangeError("Private key required for trading")

        try:
            hl_symbol = self._normalize_symbol(symbol)

            # Set leverage before placing order
            self._exchange.update_leverage(self.leverage, hl_symbol)

            # Get current price for slippage calculation
            ticker = self.fetch_ticker(symbol)
            current_price = ticker['last']

            # Calculate limit price with slippage (0.5% slippage for market-like execution)
            slippage = 0.005
            if is_buy:
                limit_price = current_price * (1 + slippage)
            else:
                limit_price = current_price * (1 - slippage)

            # Round price to appropriate precision
            limit_price = round(limit_price, 2)

            # Place IOC (Immediate-Or-Cancel) order for market-like execution
            order_result = self._exchange.order(
                coin=hl_symbol,
                is_buy=is_buy,
                sz=amount,
                limit_px=limit_price,
                order_type={'limit': {'tif': 'Ioc'}}  # IOC for market-like execution
            )

            # Parse response
            if order_result.get('status') == 'ok':
                response = order_result.get('response', {})
                data = response.get('data', {})
                statuses = data.get('statuses', [{}])
                status = statuses[0] if statuses else {}

                return {
                    'id': status.get('resting', {}).get('oid') or 'filled',
                    'symbol': self._symbol_to_ccxt_format(hl_symbol),
                    'side': 'buy' if is_buy else 'sell',
                    'amount': amount,
                    'filled': amount if 'filled' in str(status) else 0,
                    'status': 'closed' if 'filled' in str(status) else 'open',
                    'price': limit_price,
                    'timestamp': int(time.time() * 1000)
                }
            else:
                error_msg = order_result.get('response', {}).get('data', str(order_result))
                raise OrderError(f"Order failed: {error_msg}")

        except OrderError:
            raise
        except Exception as e:
            side = 'buy' if is_buy else 'sell'
            raise OrderError(f"Market {side} order failed: {str(e)}") from e

    def get_positions(self) -> List[Dict]:
        """
        Get current open positions.

        Returns:
        --------
        list
            List of position dictionaries
        """
        if not self._wallet_address:
            raise ExchangeError("Private key required for positions")

        try:
            user_state = self._info.user_state(self._wallet_address)
            positions = []

            for pos in user_state.get('assetPositions', []):
                position = pos.get('position', {})
                if float(position.get('szi', 0)) != 0:
                    positions.append({
                        'symbol': f"{position.get('coin')}/USDT",
                        'size': float(position.get('szi', 0)),
                        'entry_price': float(position.get('entryPx', 0)),
                        'mark_price': float(position.get('markPx', 0)),
                        'unrealized_pnl': float(position.get('unrealizedPnl', 0)),
                        'leverage': float(position.get('leverage', {}).get('value', 1)),
                        'liquidation_price': float(position.get('liquidationPx', 0) or 0)
                    })

            return positions

        except Exception as e:
            self._handle_error(e, "get_positions")

    def close_position(self, symbol: str) -> Dict:
        """
        Close an existing position.

        Parameters:
        -----------
        symbol : str
            Trading pair symbol

        Returns:
        --------
        dict
            Order response
        """
        if not self._exchange:
            raise ExchangeError("Private key required for trading")

        try:
            hl_symbol = self._normalize_symbol(symbol)

            # Get current position
            positions = self.get_positions()
            position = next(
                (p for p in positions if self._normalize_symbol(p['symbol']) == hl_symbol),
                None
            )

            if not position or position['size'] == 0:
                return {'status': 'no_position', 'symbol': symbol}

            # Close by placing opposite order
            size = abs(position['size'])
            is_buy = position['size'] < 0  # If short, buy to close

            return self._create_order(symbol, size, is_buy)

        except Exception as e:
            self._handle_error(e, f"close_position({symbol})")
