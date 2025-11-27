from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    """
    Centralized settings so they can be overridden (env, tests, deploy).
    Keeping this immutable helps avoid side effects.
    """                                            # Immutable settings object
    http_timeout: float = 10.0
    http_retries: int = 2
    buda_base: str = "https://www.buda.com/api/v2" #Should be in env file. 
    history_path: str = "data/history.json"        #Local JSON persistence for charts without DB

settings = Settings()
