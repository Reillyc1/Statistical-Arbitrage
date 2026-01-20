"""
Configuration management for StatArb trading system.

This module handles secure loading of API credentials from environment variables
and optional .env file support.

Usage:
------
    from config import load_config, get_exchange_config

    # Load all config (call once at startup)
    config = load_config()

    # Get exchange-specific config
    binance_config = get_exchange_config('binance')
    # Returns: {'api_key': '...', 'secret': '...'}

Environment Variables:
----------------------
    BINANCE_API_KEY      - Binance API key
    BINANCE_SECRET       - Binance API secret

    BYBIT_API_KEY        - Bybit API key
    BYBIT_SECRET         - Bybit API secret

    HYPERLIQUID_PRIVATE_KEY - Hyperliquid wallet private key

    USE_TESTNET          - Set to 'true' to use testnet (default: true)
"""

import os
from typing import Dict, Optional
from pathlib import Path

# Try to import dotenv for .env file support
try:
    from dotenv import load_dotenv
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False


class Config:
    """Configuration container for exchange credentials."""

    def __init__(self):
        self._loaded = False
        self._config = {}

    def load(self, env_file: Optional[str] = None) -> Dict:
        """
        Load configuration from environment variables and optional .env file.

        Parameters:
        -----------
        env_file : str, optional
            Path to .env file. If not specified, looks for .env in current
            directory and parent directories.

        Returns:
        --------
        dict
            Loaded configuration dictionary
        """
        # Load from .env file if available
        if DOTENV_AVAILABLE:
            if env_file:
                load_dotenv(env_file)
            else:
                # Look for .env in current and parent directories
                for path in ['.env', '../.env', Path.home() / '.statarb' / '.env']:
                    if Path(path).exists():
                        load_dotenv(path)
                        print(f"Loaded config from: {path}")
                        break

        # Load Binance credentials
        self._config['binance'] = {
            'api_key': os.getenv('BINANCE_API_KEY'),
            'secret': os.getenv('BINANCE_SECRET'),
        }

        # Load Bybit credentials
        self._config['bybit'] = {
            'api_key': os.getenv('BYBIT_API_KEY'),
            'secret': os.getenv('BYBIT_SECRET'),
        }

        # Load Hyperliquid credentials
        self._config['hyperliquid'] = {
            'private_key': os.getenv('HYPERLIQUID_PRIVATE_KEY'),
        }

        # Global settings
        self._config['settings'] = {
            'use_testnet': os.getenv('USE_TESTNET', 'true').lower() == 'true',
        }

        self._loaded = True
        return self._config

    def get_exchange_config(self, exchange_id: str) -> Dict:
        """
        Get configuration for a specific exchange.

        Parameters:
        -----------
        exchange_id : str
            Exchange identifier ('binance', 'bybit', or 'hyperliquid')

        Returns:
        --------
        dict
            Exchange-specific configuration
        """
        if not self._loaded:
            self.load()

        exchange_id = exchange_id.lower()
        if exchange_id not in self._config:
            raise ValueError(f"Unknown exchange: {exchange_id}")

        return self._config[exchange_id]

    def get_settings(self) -> Dict:
        """Get global settings."""
        if not self._loaded:
            self.load()
        return self._config.get('settings', {})

    @property
    def use_testnet(self) -> bool:
        """Check if testnet mode is enabled."""
        return self.get_settings().get('use_testnet', True)

    def is_configured(self, exchange_id: str) -> bool:
        """
        Check if an exchange has credentials configured.

        Parameters:
        -----------
        exchange_id : str
            Exchange identifier

        Returns:
        --------
        bool
            True if credentials are available
        """
        config = self.get_exchange_config(exchange_id)

        if exchange_id == 'hyperliquid':
            return bool(config.get('private_key'))
        else:
            return bool(config.get('api_key') and config.get('secret'))


# Global config instance
_config = Config()


def load_config(env_file: Optional[str] = None) -> Dict:
    """
    Load configuration from environment variables.

    Parameters:
    -----------
    env_file : str, optional
        Path to .env file

    Returns:
    --------
    dict
        Loaded configuration
    """
    return _config.load(env_file)


def get_exchange_config(exchange_id: str) -> Dict:
    """
    Get configuration for a specific exchange.

    Parameters:
    -----------
    exchange_id : str
        Exchange identifier

    Returns:
    --------
    dict
        Exchange credentials
    """
    return _config.get_exchange_config(exchange_id)


def is_exchange_configured(exchange_id: str) -> bool:
    """
    Check if an exchange has credentials configured.

    Parameters:
    -----------
    exchange_id : str
        Exchange identifier

    Returns:
    --------
    bool
        True if credentials are available
    """
    return _config.is_configured(exchange_id)


def use_testnet() -> bool:
    """Check if testnet mode is enabled."""
    return _config.use_testnet


# Example .env file template
ENV_TEMPLATE = """# StatArb Exchange Configuration
# Copy this file to .env and fill in your credentials

# Binance (spot trading)
BINANCE_API_KEY=your_binance_api_key_here
BINANCE_SECRET=your_binance_secret_here

# Bybit (spot trading)
BYBIT_API_KEY=your_bybit_api_key_here
BYBIT_SECRET=your_bybit_secret_here

# Hyperliquid (perpetual trading)
# WARNING: This is your wallet private key - keep it secure!
HYPERLIQUID_PRIVATE_KEY=your_ethereum_private_key_here

# Global settings
USE_TESTNET=true
"""


def create_env_template(path: str = '.env.example') -> None:
    """
    Create a template .env file.

    Parameters:
    -----------
    path : str
        Path where to create the template file
    """
    with open(path, 'w') as f:
        f.write(ENV_TEMPLATE)
    print(f"Created template at: {path}")
    print("Copy to .env and fill in your credentials.")
