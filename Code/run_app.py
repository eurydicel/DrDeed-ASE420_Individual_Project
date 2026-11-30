from drdeed.bootstrap import create_application_service
from drdeed.ui import run_ui


if __name__ == "__main__":
    run_ui(create_application_service())
