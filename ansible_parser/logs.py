"""Module to handle parsing Ansible log files."""
import re
from datetime import datetime
from typing import Iterable, Iterator, List, Optional, Tuple

from ansible_parser._output import normalise_output
from ansible_parser.play import Play

_LOG_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{1,6})(?: [^|]*)? \| ")


def _records(lines: Iterable[str]) -> Iterator[Tuple[str, str]]:
    """Yield a timestamp and a complete message, including unprefixed lines."""
    parts: List[str] = []
    timestamp = ""
    for line in lines:
        line = normalise_output(line).rstrip("\n")
        prefix = _LOG_PREFIX.match(line)
        if prefix:
            if parts:
                yield timestamp, "\n".join(parts)
            timestamp = prefix.group(1)
            parts = [line[prefix.end():]]
        elif parts:
            parts.append(line)
    if parts:
        yield timestamp, "\n".join(parts)


class Logs(object):
    """Class to handle parsing Ansible log files."""

    __slots__ = (
        '_from_date',
        '_last_play_time',
        '_plays',
    )

    def __init__(self, log_file: str, from_date: Optional[datetime] = None):
        """
        Init for Logs.

        :param log_file: Full path to the log file
        :param from_date: datetime start extracting plays from
        """
        self._from_date: Optional[datetime] = from_date
        self._last_play_time: Optional[datetime] = None
        self._plays: List[Play] = []
        self._process_log(log_file=log_file)

    def _process_log(self, log_file: str):
        """
        Process the provided log file.

        :param log_file: Full path to the log file
        """
        sections: List[List[str]] = []
        with open(log_file, 'r') as fh:
            for timestamp, message in _records(fh):
                if message.startswith('PLAY ['):
                    if sections:
                        self._plays.append(Play._from_log(sections))
                    sections = [[message]] if self.date_of_interest(timestamp) else []
                elif sections:
                    if message.startswith(('TASK [', 'PLAY RECAP *', 'ERROR!')):
                        sections.append([message])
                    else:
                        sections[-1].append(message)
        if sections:
            self._plays.append(Play._from_log(sections))

    def date_of_interest(self, date: str) -> bool:
        """
        Check to ensure the date provided is greater than the date of the play.

        :param date: Date the play was carried out

        :return: True if of interest otherwise False
        """
        play_date = datetime.strptime(date, '%Y-%m-%d %H:%M:%S,%f')
        if not self._from_date or play_date > self._from_date:
            self._last_play_time = play_date
            return True
        return False

    @property
    def plays(self) -> List[Play]:
        """
        Property to provide found plays.

        :return: List of plays
        """
        return self._plays

    @property
    def last_processed_time(self) -> Optional[datetime]:
        """
        Property to provide the time and date the last play was processed from the log file.

        :return: datetime of the last play or None if no plays processed
        """
        return self._last_play_time
