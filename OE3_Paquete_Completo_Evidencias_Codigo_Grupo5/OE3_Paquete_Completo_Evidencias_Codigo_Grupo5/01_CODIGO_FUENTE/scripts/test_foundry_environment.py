"""Safe process-only defaults for regression; never loads real inference credentials."""

import os


def isolate_foundry():
    for name in (
        "FOUNDRY_ENDPOINT",
        "FOUNDRY_API_KEY",
        "FOUNDRY_DEPLOYMENT",
        "FOUNDRY_CONTEXT_TOKENS",
        "FOUNDRY_DEPLOYMENT_MAX_OUTPUT_TOKENS",
        "FOUNDRY_REAL_CALL_LIMIT",
    ):
        os.environ[name] = ""
    # Explicit empty override also masks a campaign persisted in the private .env.
    os.environ["FOUNDRY_ADDITIONAL_BUDGET"] = ""
    os.environ.update(
        FOUNDRY_CONSUMPTION_APPROVED="false",
        FOUNDRY_ADDITIONAL_CONSUMPTION_APPROVED="false",
        FOUNDRY_MODEL="Phi-4-mini-instruct",
        FOUNDRY_RESPONSE_FORMAT="text",
        FOUNDRY_MAX_OUTPUT_TOKENS="512",
        FOUNDRY_TIMEOUT_SECONDS="30",
        FOUNDRY_MAX_CONCURRENT="2",
        FOUNDRY_DAILY_REQUEST_LIMIT="10",
    )
