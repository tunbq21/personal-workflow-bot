class DatabaseConnectionError(Exception):
    """Exception raised when unable to connect to or query the database."""
    def __init__(self, message="Database connection or query failed"):
        self.message = message
        super().__init__(self.message)
