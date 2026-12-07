"""Task 3 evaluation and experiment logging against XML ground-truth datasets."""

from .evaluate import evaluate_dataset, evaluate_pair, format_report, log_experiments

__all__ = ["evaluate_dataset", "evaluate_pair", "format_report", "log_experiments"]
