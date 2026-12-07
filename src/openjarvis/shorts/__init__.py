"""Shorts pipeline: topic -> script -> rendered video -> YouTube upload.

See ``docs/shorts-pipeline.md`` for the design. Entry points:

* :func:`openjarvis.shorts.pipeline.run_pipeline` (Python)
* ``jarvis shorts run`` (CLI)
* a scheduler task whose metadata has ``{"action": "shorts_run"}``
"""

from openjarvis.shorts.script import Script, write_script
from openjarvis.shorts.topics import TopicBank

__all__ = ["Script", "TopicBank", "write_script"]
