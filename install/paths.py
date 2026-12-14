import os
import platform

from pathlib import Path

class InstallPaths:
    def __init__(self, app_dir=None, config_dir=None, data_dir=None, launcher_dir=None):
        self.system = platform.system()
        self.home_dir = Path.home()

        self.detect_system(app_dir, config_dir,  data_dir, launcher_dir)
        self.normalize_paths()
        self.validatePaths()

    def _Linux_Paths(self, app_dir=None, config_dir=None, data_dir=None, launcher_dir=None):
        self.app_dir = self.home_dir / ".local/share/Vebiora" if app_dir is None else Path(app_dir)
        self.config_dir = self.home_dir / ".config/Vebiora" if config_dir is None else Path(config_dir)
        self.data_dir = self.home_dir / ".local/share/Vebiora-data" if data_dir is None else Path(data_dir)
        self.cache_dir = self.home_dir / ".cache/Vebiora"
        self.launcher_dir = self.home_dir / ".local/bin" if launcher_dir is None else Path(launcher_dir)
        self.versions_dir = self.app_dir / "versions"
        self.current_dir = self.app_dir / "current"
        self.state_file = self.app_dir / "installation.json"

    def _windows_Path(self, app_dir=None, config_dir=None, data_dir=None, launcher_dir=None):
        self.app_dir = self.home_dir / "AppData/Local/Programs/Vebiora" if app_dir is None else Path(app_dir)
        self.config_dir = self.home_dir / "AppData/Roaming/Vebiora" if config_dir is None else Path(config_dir)
        self.data_dir = self.home_dir / "AppData/Local/Vebiora/Data" if data_dir is None else Path(data_dir)
        self.cache_dir = self.home_dir / "AppData/Local/Vebiora/Cache"
        self.launcher_dir = self.home_dir / "AppData/Local/Programs/Vebiora/bin" if launcher_dir is None else Path(launcher_dir)
        self.versions_dir = self.app_dir / "versions"
        self.current_dir = self.app_dir / "current"
        self.state_file = self.app_dir / "installation.json"

    def _MacOS_Paths(self, app_dir=None, config_dir=None, data_dir=None, launcher_dir=None):
        self.app_dir = self.home_dir / "Library/Application Support/Vebiora" if app_dir is None else Path(app_dir)
        self.config_dir = self.home_dir / "Library/Application Support/Vebiora/Config" if config_dir is None else Path(config_dir)
        self.data_dir = self.home_dir / "Library/Application Support/Vebiora/Data" if data_dir is None else Path(data_dir)
        self.cache_dir = self.home_dir / "Library/Caches/Vebiora"
        self.launcher_dir = self.home_dir / ".local/bin" if launcher_dir is None else Path(launcher_dir)
        self.versions_dir = self.app_dir / "versions"
        self.current_dir = self.app_dir / "current"
        self.state_file = self.app_dir / "installation.json"

    def detect_system(self, app_dir=None, config_dir=None, data_dir=None, launcher_dir=None):
        if self.system == "Linux":
            self._Linux_Paths(app_dir, config_dir, data_dir, launcher_dir)
        elif self.system == "Windows":
            self._windows_Path(app_dir, config_dir, data_dir, launcher_dir)
        elif self.system == "Darwin":
            self._MacOS_Paths(app_dir, config_dir, data_dir, launcher_dir)
        else:
            raise NotImplementedError(f"Unsupported operating system: {self.system}")

    def normalizePath(self, path):
        return Path(path).expanduser().resolve()

    def normalize_paths(self):
        paths = [
            "app_dir",
            "config_dir",
            "data_dir",
            "cache_dir",
            "launcher_dir",
            "versions_dir",
            "current_dir",
            "state_file"
        ]
        for name in paths:
            setattr(self, name, self.normalizePath(getattr(self, name)))

    def validatePaths(self):
        paths = [
            self.app_dir,
            self.config_dir,
            self.data_dir,
            self.cache_dir,
            self.launcher_dir,
            self.versions_dir,
            self.current_dir,
            self.state_file
        ]
        for path in paths:
            if path.exists() and not path.is_dir():
                raise NotADirectoryError(f"The path {path} exists but is not a directory.")

            parent = path

            while not parent.exists():
                parent = parent.parent

            if not parent.is_dir():
                raise NotADirectoryError(f"The parent path {parent} is not a directory.")

            if not os.access(parent, os.W_OK):
                raise PermissionError(f"The path {path} is not writable.")