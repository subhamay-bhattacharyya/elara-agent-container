"""
Elara — Module 03 (Runtime) configuration loader.

Module 03 deploys the self-contained agent from Module 02 onto AgentCore
Runtime with the *smallest possible change*. The only real difference from
Module 02 is the entrypoint (BedrockAgentCoreApp) — the tools are still
simulated and there is no Knowledge Base yet (that arrives in Module 04).

This module reads just two values from a Secrets Manager secret (JSON object):
  model_id  — Bedrock model ID
  region    — AWS Region

The secret name is taken from the AWS_SECRET environment vElarable. If it is
unset (e.g. local development) or the secret cannot be read, the loader falls
back to environment vElarables (MODEL_ID / AWS_REGION) and then the defaults.
"""

import json
import logging
import os

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

_DEFAULTS = {
    "model_id": "us.anthropic.claude-sonnet-4-6",
    "region": "us-east-1",
}


def _load_from_secrets_manager(region: str) -> dict:
    """Read config values from the secret named by the AWS_SECRET env var.

    The secret's SecretString must be a JSON object, e.g.
    {"model_id": "us.anthropic.claude-sonnet-4-6", "region": "us-east-1"}.
    """
    secret_name = os.environ.get(
        "AWS_SECRET", "elara-app-secret-devl-us-east-1"
    ).strip()
    if not secret_name:
        return {}
    try:
        client = boto3.client("secretsmanager", region_name=region)
        response = client.get_secret_value(SecretId=secret_name)
        values = json.loads(response["SecretString"])
        if not isinstance(values, dict):
            logger.warning(
                "Secret %s is not a JSON object; using fallbacks", secret_name
            )
            return {}
        return {str(key): str(value) for key, value in values.items()}
    except ClientError as error:
        logger.warning(
            "Secrets Manager unavailable (%s); using fallbacks",
            error.response["Error"]["Code"],
        )
        return {}
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        logger.warning(
            "Secret %s is not valid JSON (%s); using fallbacks", secret_name, error
        )
        return {}
    except Exception as error:  # noqa: BLE001
        logger.warning("Secrets Manager load failed (%s); using fallbacks", error)
        return {}


def _resolve(key: str, secret: dict) -> str:
    return secret.get(key) or os.environ.get(key.upper()) or _DEFAULTS[key]


class AgentConfig:
    """Configuration snapshot loaded once when the agent starts."""

    def __init__(self):
        self.region = os.environ.get("AWS_REGION", _DEFAULTS["region"])
        secret = _load_from_secrets_manager(self.region)
        self.model_id = _resolve("model_id", secret)

    def __repr__(self):
        return f"AgentConfig(region={self.region!r}, model_id={self.model_id!r})"


cfg = AgentConfig()
