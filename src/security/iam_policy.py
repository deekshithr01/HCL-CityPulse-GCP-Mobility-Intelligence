
"""Local role-based access control for CityPulse."""

import json
from pathlib import Path


class IAMPolicy:
    """Evaluate access using the CityPulse IAM JSON configuration."""

    def __init__(self, config_path=None):
        project_root = Path(__file__).resolve().parents[2]

        if config_path is None:
            config_path = project_root / "config" / "iam_roles.json"

        with open(config_path, "r", encoding="utf-8") as file:
            self.config = json.load(file)

        if self.config.get("default_policy") != "DENY":
            raise ValueError("CityPulse IAM must use default DENY policy.")

        self.roles = self.config.get("roles", {})

    def is_allowed(self, role, resource, action):
        """Return True only when the permission is explicitly granted."""

        role_config = self.roles.get(role.lower())

        if not isinstance(role_config, dict):
            return False

        for permission in role_config.get("permissions", []):
            if permission.get("resource") != resource.lower():
                continue

            if action.lower() in permission.get("actions", []):
                return True

        return False

    def check_access(self, role, resource, action):
        """Return an access decision with a descriptive message."""

        allowed = self.is_allowed(role, resource, action)

        return {
            "allowed": allowed,
            "role": role,
            "resource": resource,
            "action": action,
            "message": (
                "Access granted"
                if allowed
                else "Access denied: permission not explicitly granted"
            ),
        }
