# Statistical Arbitrage Trading System

A quantitative trading system implementing **pairs trading** strategies for cryptocurrency markets. The system identifies cointegrated asset pairs and exploits temporary pricing divergences using statistical methods.

## Overview

Statistical arbitrage (stat arb) is a market-neutral trading strategy that profits from pricing inefficiencies between related securities. This implementation:

- Uses **cointegration analysis** to identify tradeable pairs
- Calculates **z-scores** to detect mean-reversion opportunities
- Supports multiple exchanges: **Binance**, **Bybit**, and **Hyperliquid**
- Includes backtesting framework with comprehensive performance metrics

## Features

- **Pair Selection**: Automated cointegration testing across multiple assets
- **Signal Generation**: Z-score based entry/exit signals with configurable thresholds
- **Multi-Exchange Support**: Unified adapter interface for spot and perpetual trading
- **Risk Management**: Stop-loss enforcement, position sizing, and drawdown monitoring
- **Backtesting**: Historical simulation with Sharpe, Sortino, and Calmar ratios
- **Paper Trading**: Safe simulation mode for strategy validation

## Project Structure

```
StatArb/
├── config.py                    # Configuration and credential management
├── exchanges/                   # Exchange integration layer
│   ├── __init__.py             # Package exports and factory function
│   ├── base.py                 # Abstract base class for adapters
│   ├── ccxt_adapter.py         # Binance/Bybit implementation (CCXT)
│   └── hyperliquid_adapter.py  # Hyperliquid perpetual trading
├── statarb_strategy.ipynb      # Main strategy notebook
├── requirements.txt            # Python dependencies
└── .env.example                # Configuration template
```

## Installation

### Prerequisites

- Python 3.9+
- pip package manager

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/StatArb.git
   cd StatArb
   ```

2. **Create virtual environment** (recommended)
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API credentials**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your exchange API keys.

## Configuration

Create a `.env` file with your credentials:

```env
# Binance (spot trading)
BINANCE_API_KEY=your_api_key
BINANCE_SECRET=your_secret

# Bybit (spot trading)
BYBIT_API_KEY=your_api_key
BYBIT_SECRET=your_secret

# Hyperliquid (perpetual trading)
HYPERLIQUID_PRIVATE_KEY=your_ethereum_private_key

# Global settings
USE_TESTNET=true
```

**Important**: Always start with `USE_TESTNET=true` for testing.

## Usage

### Running the Strategy

1. **Open Jupyter Notebook**
   ```bash
   jupyter notebook statarb_strategy.ipynb
   ```

2. **Execute cells sequentially** to:
   - Load historical data
   - Run cointegration tests
   - Generate trading signals
   - Backtest the strategy
   - (Optional) Run live/paper trading

### Quick Start Example

```python
from exchanges import create_exchange_adapter
from config import load_config

# Load configuration
config = load_config()

# Create exchange adapter
adapter = create_exchange_adapter(
    'binance',
    api_key=config['binance']['api_key'],
    secret=config['binance']['secret'],
    testnet=True
)

# Fetch OHLCV data
btc_data = adapter.fetch_ohlcv('BTC/USDT', timeframe='1h', limit=500)
eth_data = adapter.fetch_ohlcv('ETH/USDT', timeframe='1h', limit=500)
```

### Exchange Adapters

```python
# Binance Spot
from exchanges import CCXTAdapter
binance = CCXTAdapter('binance', api_key='...', secret='...', testnet=True)

# Bybit Spot
bybit = CCXTAdapter('bybit', api_key='...', secret='...', testnet=True)

# Hyperliquid Perpetuals
from exchanges import HyperliquidAdapter
hl = HyperliquidAdapter(private_key='...', testnet=True, leverage=1)
```

## Strategy Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `entry_threshold` | 2.0 | Z-score threshold for entry |
| `exit_threshold` | 0.5 | Z-score threshold for exit |
| `lookback_window` | 100 | Periods for rolling calculations |
| `stop_loss` | 0.05 | Stop-loss percentage (5%) |
| `timeframe` | 1h | Candlestick timeframe |

## Performance Metrics

The backtesting framework calculates:

- **Sharpe Ratio**: Risk-adjusted returns
- **Sortino Ratio**: Downside risk-adjusted returns
- **Calmar Ratio**: Return vs maximum drawdown
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Win Rate**: Percentage of profitable trades

## Supported Exchanges

| Exchange | Type | Status |
|----------|------|--------|
| Binance | Spot | Supported |
| Bybit | Spot | Supported |
| Hyperliquid | Perpetual | Supported |

## Risk Warning

**This software is for educational and research purposes only.**

- Cryptocurrency trading involves substantial risk of loss
- Past performance does not guarantee future results
- Always test thoroughly on testnet before using real capital
- Never invest more than you can afford to lose

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions are welcome. Please open an issue to discuss proposed changes.
