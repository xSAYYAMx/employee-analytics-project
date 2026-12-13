"""MySQL connection management using a Singleton configuration manager.

The manager itself is a Singleton. Connections are deliberately short-lived:
each operation gets its own connection and closes it, which is safer for
concurrent Streamlit sessions than sharing one global connection object.
"""

from contextlib import contextmanager
import os
from threading import Lock
from typing import Iterator, Optional


from .exceptions import ConfigurationError, DatabaseOperationError


class DatabaseConnection:
    """Singleton responsible for MySQL configuration and connection lifecycle."""

    _instance = None
    _instance_lock = Lock()

    def __new__(cls, *args, **kwargs):
        # Managers may inherit this class without themselves becoming singletons.
        if cls is not DatabaseConnection:
            return super().__new__(cls)
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config: Optional[dict] = None):
        if getattr(self, "_initialized", False):
            if config:
                self.configure(config)
            return
        self._config = {}
        self._initialized = True
        self.configure(config or self._config_from_environment())

    # @staticmethod
    # def _config_from_environment() -> dict:
    #     """Read credentials from environment variables; never hard-code secrets."""
    #     return {
    #         "host": os.getenv("DB_HOST", "localhost"),
    #         "port": int(os.getenv("DB_PORT", "3306")),
    #         "user": os.getenv("DB_USER", "root"),
    #         "password": os.getenv("DB_PASSWORD", ""),
    #         "database": os.getenv("DB_NAME", "employee_oltp"),
    #         "connection_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
    #     }

    @staticmethod
    def _config_from_environment() -> dict:
        """Read credentials and SSL settings from environment variables."""
        config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", "employee_oltp"),
            "connection_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
        }

        ssl_ca = os.getenv("DB_SSL_CA")
        if ssl_ca:
            config.update({
                "ssl_ca": ssl_ca,
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
            })

        return config

    def configure(self, config: dict) -> None:
        """Update connection settings (useful for tests and local deployments)."""
        # allowed = {"host", "port", "user", "password", "database", "connection_timeout"}
        allowed = {
    "host", "port", "user", "password", "database",
    "connection_timeout", "ssl_ca",
    "ssl_verify_cert", "ssl_verify_identity"
}
        unknown = set(config) - allowed
        if unknown:
            raise ConfigurationError(f"Unsupported database settings: {', '.join(sorted(unknown))}")
        self._config.update(config)

    def get_connection(self):
        """Create and return a new MySQL connection."""
        required = ("host", "user", "database")
        missing = [key for key in required if not self._config.get(key)]
        if missing:
            raise ConfigurationError(f"Missing database configuration: {', '.join(missing)}")
        try:
            import mysql.connector
            return mysql.connector.connect(**self._config)
        except ImportError as exc:
            raise DatabaseOperationError(
                "mysql-connector-python is not installed. Run: pip install -r requirements.txt"
            ) from exc
        except Exception as exc:
            raise DatabaseOperationError(f"Could not connect to MySQL: {exc}") from exc

    @contextmanager
    def connection(self, commit: bool = False) -> Iterator:
        """Yield a connection and guarantee rollback/close on exit."""
        conn = self.get_connection()
        try:
            yield conn
            if commit:
                conn.commit()
        except Exception:
            if conn.is_connected():
                conn.rollback()
            raise
        finally:
            if conn.is_connected():
                conn.close()

    def test_connection(self) -> bool:
        """Return True when MySQL is reachable; otherwise raise a clear error."""
        with self.connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT 1")
                return cursor.fetchone()[0] == 1
            finally:
                cursor.close()
