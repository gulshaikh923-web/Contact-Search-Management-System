"""Application entry point for the Contact Search Management System."""

from src.gui.app import ContactManagerApp


def main() -> None:
    """Initialize and launch the Contact Search Management System GUI."""
    app = ContactManagerApp()
    app.run()


if __name__ == "__main__":
    main()
