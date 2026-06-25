"""Word frequency counting for plain text files.

The public surface is small: :func:`count_text`, :func:`count_words`,
and :func:`top_counts`, with :class:`Count` and :class:`Tally` as the
data carriers.
"""

from wordfreq.core import Count, Tally, count_text, count_words, top_counts

__all__ = ["Count", "Tally", "count_text", "count_words", "top_counts"]
__version__ = "0.1.0"
