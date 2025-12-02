from typing import Any, Dict

# Only file/system operations are risky, not UI automation actions
RISKY_ACTIONS = {"delete", "write_file", "download", "move_file", "rm", "remove"}

def needs_confirmation(step: Dict[str, Any]) -> bool:
    """
    Check if an action requires user confirmation.
    
    Note: 'move' action in executor is for mouse movement (safe), not file operations.
    File move operations would use different action names like 'move_file'.
    """
    action = step.get("action", "")
    return action in RISKY_ACTIONS
