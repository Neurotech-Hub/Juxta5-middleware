from typing import Optional
import json
import os.path
import pathlib


def process_file(file_path: str) -> Optional[str]:
    """
    Process a single CSV file by creating an adjacent JSON file that contains
    the size in bytes of the original CSV file.

    Args:
        file_path: Full path to the file to process.

    Returns:
        The path to the created JSON file as a string, or None if the input
        file is not a CSV or an error occurs.
    """

    if not isinstance(file_path, str) or not file_path.lower().endswith(".csv"):
        return None

    try:
        file_size_bytes = int(os.path.getsize(file_path))

        original_path = pathlib.Path(file_path)
        output_path = original_path.with_suffix(".json")

        with open(output_path, "w", encoding="utf-8") as output_file:
            # Compact JSON: e.g., {"size":123}
            json.dump({"size": file_size_bytes}, output_file, separators=(",", ":"))

        return str(output_path)

    except Exception as error:
        print(f"Error processing {file_path}: {error}")
        return None


