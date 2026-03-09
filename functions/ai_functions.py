"""
AI function dispatcher – maps Deepgram function-call names to service methods.

When the Deepgram Voice Agent decides to call a function, this module
routes the call to the appropriate service and returns the result as
a JSON-serialisable dict.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from services.doctor_service import check_doctor_availability
from services.appointment_service import (
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
    find_appointment_by_phone,
)

logger = logging.getLogger(__name__)

# ── Registry of available functions ──────────────────────────────────

FUNCTION_MAP: dict[str, Any] = {
    "check_doctor_availability": check_doctor_availability,
    "book_appointment": book_appointment,
    "cancel_appointment": cancel_appointment,
    "reschedule_appointment": reschedule_appointment,
    "find_appointment_by_phone": find_appointment_by_phone,
}


async def handle_function_call(
    function_name: str,
    function_args: dict[str, Any],
) -> str:
    """
    Dispatch an AI function call and return the JSON result string.

    Parameters
    ----------
    function_name : str
        Name of the function the AI wants to call.
    function_args : dict
        Arguments provided by the AI.

    Returns
    -------
    str
        JSON string with the result (to be fed back to the AI).
    """
    handler = FUNCTION_MAP.get(function_name)
    if handler is None:
        logger.warning("Unknown function requested: %s", function_name)
        return json.dumps({"error": f"Unknown function: {function_name}"})

    logger.info("Calling function %s with args %s", function_name, function_args)

    try:
        # Coerce types for functions that expect int IDs
        if function_name == "cancel_appointment" and "appointment_id" in function_args:
            function_args["appointment_id"] = int(function_args["appointment_id"])
        if (
            function_name == "reschedule_appointment"
            and "appointment_id" in function_args
        ):
            function_args["appointment_id"] = int(function_args["appointment_id"])

        result = await handler(**function_args)
    except Exception as exc:
        logger.exception("Function %s failed", function_name)
        result = {"error": str(exc)}

    return json.dumps(result, default=str)
