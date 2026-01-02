"""Threading utilities for running git operations without blocking the UI."""

import threading
from typing import Callable, Any, Optional

from gi.repository import GLib


class AsyncOperation:
    """Run an operation in a background thread with GUI callbacks.

    This class allows executing potentially slow operations (like git commands)
    in a background thread while safely calling back to the main GTK thread
    when the operation completes.

    Example:
        def do_fetch():
            return repo.fetch()

        def on_complete(result):
            if result.success:
                show_success_dialog()
            else:
                show_error_dialog(result.stderr)

        op = AsyncOperation(do_fetch, on_complete)
        op.start()
    """

    def __init__(
        self,
        operation: Callable[[], Any],
        on_complete: Callable[[Any], None],
        on_error: Optional[Callable[[Exception], None]] = None
    ):
        """Initialize the async operation.

        Args:
            operation: Function to run in background thread.
            on_complete: Callback for successful completion (called on main thread).
            on_error: Optional callback for exceptions (called on main thread).
        """
        self.operation = operation
        self.on_complete = on_complete
        self.on_error = on_error
        self._thread: Optional[threading.Thread] = None
        self._cancelled = False

    def start(self):
        """Start the background operation."""
        self._cancelled = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def cancel(self):
        """Mark the operation as cancelled (callbacks won't be called)."""
        self._cancelled = True

    def _run(self):
        """Execute the operation and schedule callbacks on main thread."""
        try:
            result = self.operation()
            if not self._cancelled:
                GLib.idle_add(self._complete_callback, result)
        except Exception as e:
            if not self._cancelled and self.on_error:
                GLib.idle_add(self._error_callback, e)

    def _complete_callback(self, result) -> bool:
        """Callback executed on main thread after successful completion."""
        if not self._cancelled:
            self.on_complete(result)
        return False  # Remove from idle queue

    def _error_callback(self, error: Exception) -> bool:
        """Callback executed on main thread after error."""
        if not self._cancelled and self.on_error:
            self.on_error(error)
        return False  # Remove from idle queue


def run_async(
    operation: Callable[[], Any],
    on_complete: Callable[[Any], None],
    on_error: Optional[Callable[[Exception], None]] = None
) -> AsyncOperation:
    """Convenience function to run an operation asynchronously.

    Args:
        operation: Function to run in background.
        on_complete: Success callback.
        on_error: Error callback.

    Returns:
        The AsyncOperation instance (can be used to cancel).
    """
    op = AsyncOperation(operation, on_complete, on_error)
    op.start()
    return op
