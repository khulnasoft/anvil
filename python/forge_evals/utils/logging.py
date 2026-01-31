"""Logging utilities."""

import logging
import sys
from typing import Optional
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import Progress, TaskID


def setup_logging(
    level: str = "INFO",
    console: Optional[Console] = None
) -> logging.Logger:
    """Setup logging with Rich formatting."""
    
    # Create logger
    logger = logging.getLogger("forge_evals")
    logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create console if not provided
    if console is None:
        console = Console()
    
    # Add Rich handler
    handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        markup=True,
        rich_tracebacks=True
    )
    
    formatter = logging.Formatter(
        "%(message)s",
        datefmt="[%X]"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger


class ProgressTracker:
    """Progress tracking utility."""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.is_tty = self.console.is_terminal
        self.progress = Progress(console=self.console) if self.is_tty else None
        self.tasks = {}
    
    def start(self):
        """Start progress tracking."""
        if self.progress:
            self.progress.start()
    
    def stop(self):
        """Stop progress tracking."""
        if self.progress:
            self.progress.stop()
    
    def add_task(self, description: str, total: int) -> TaskID:
        """Add a new progress task."""
        if self.progress:
            task_id = self.progress.add_task(description, total=total)
            self.tasks[task_id] = description
            return task_id
        return TaskID(0)
    
    def update(self, task_id: TaskID, advance: int = 1):
        """Update progress task."""
        if self.progress:
            self.progress.update(task_id, advance=advance)
        else:
            print(f"Progress: {self.tasks.get(task_id, 'Task')} updated (+{advance})")
    
    def complete(self, task_id: TaskID):
        """Complete a task."""
        if self.progress:
            self.progress.update(task_id, completed=self.progress.tasks[task_id].total)
