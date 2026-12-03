"""Read-only SiYuan token utilization analysis, independent of generation."""

__version__ = "0.1.2"


def analyze(source):
    """Analyze an AnalysisInput without filesystem, database or runtime writes."""
    from .core import analyze as implementation
    return implementation(source)
