from tools.decorator import tool
import json

@tool()
def json_is_valid(s: str) -> bool:
    """
    Check if the input string is valid JSON.

    Args:
        s: The string to check.

    Returns:
        True if the string is valid JSON, False otherwise.
    """
    # LLMs often generate JSON strings as output and need to validate them before processing.
    # This tool helps verify that a string is valid JSON, which is useful for:
    # 1. Validating LLM-generated structured output
    # 2. Checking API responses before parsing
    # 3. Ensuring data integrity when working with JSON configurations
    try:
        json.loads(s)
        return True
    except (json.JSONDecodeError, TypeError):
        return False

if __name__ == "__main__":
    print(json_is_valid.to_string())