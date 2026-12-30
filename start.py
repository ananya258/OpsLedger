import os
import sys
import subprocess

from pathlib import Path

from initialize_demo import initialize_demo


BASE_DIR = Path(__file__).resolve().parent


def main():

    # Create the database if it does not exist

    initialize_demo()

    # Read the deployment port

    port = os.getenv("PORT", "8501")

    # Start the Streamlit application

    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(BASE_DIR / "app.py"),
        "--server.address=0.0.0.0",
        f"--server.port={port}",
        "--server.headless=true"
    ]

    subprocess.run(
        command,
        cwd=BASE_DIR,
        check=True
    )


if __name__ == "__main__":

    main()