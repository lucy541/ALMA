"""Console email provider for zero-credential local runs."""


class ConsoleEmailService:
    """Logs the full email instead of sending it."""

    def send(self, to: str, subject: str, html: str) -> None:
        print(
            f"Console email\nTo: {to}\nSubject: {subject}\nHTML:\n{html}",
            flush=True,
        )
