"""
    
    Mini profiling tool for your projects
    https://github.com/kadir014/miniprofiler

"""

from dataclasses import dataclass
from contextlib import contextmanager
from time import perf_counter
from statistics import stdev


__version__ = "0.0.2"


def percentile(samples: list[float], percent: float) -> float:
    """
    Calculate the Nth percentile given timing samples.
    
    Parameters
    ----------
    samples
        Array of timing calculations
    percent
        Percentile in range [0, 100]
    """
    
    n = len(samples)
    if n == 0:
        return 0.0

    samples = sorted(samples)
    k = (n - 1.0) * (percent / 100.0)
    f = int(k)
    c = int(min(f + 1, n - 1))

    if f == c:
        return samples[int(k)]

    return samples[f] + (samples[c] - samples[f]) * (k - f)


@dataclass
class MetricSummary:
    """
    Profiling summary over a period of samples for a single metric.

    Attributes
    ----------
    avg
        Average of timings in seconds.
    min
        Minimum of timings in seconds.
    max
        Maximum of timings in seconds.
    p95
        95th percentile timing in seconds.
    p99
        99th percentile timing in seconds.
    stdev
        Standard deviation of timings in seconds.
    last
        Latest timing sample recorded in seconds.
    samples
        Number of timing samples aggregated to calculate summary statistics.
    total
        Sum of all timing samples aggregated.
    name
        Name of the metric.
    """

    avg: float
    min: float
    max: float
    p95: float
    p99: float
    stdev: float
    last: float
    samples: int
    total: float
    name: str


class Profiler:
    """
    A lightweight execution-time profiler.

    Records repeated timing samples across multiple runs and computes summary
    statistics such as average time, percentiles and standard deviation.

    Sample usage
    ```
    profiler = Profiler()

    while application_running:
        with profiler.profile("some_metric"):
            # profiled, heavy code here

    print("Summary:")
    print(profiler["some_metric"])
    ```
    """
    
    def __init__(self, max_samples: int | None = None) -> None:
        """
        Parameters
        ----------
        max_samples
            Maximum number of recent timing samples to retain per metric.
            If None, samples accumulate indefinitely.
        """
        self.__timings = dict()

        self.max_samples = max_samples

    def __getitem__(self, metric: str) -> MetricSummary:
        """ Return a profiled metric summary. """

        return MetricSummary(
            avg = self.__timings[metric]["avg"],
            min = self.__timings[metric]["min"],
            max = self.__timings[metric]["max"],
            p95 = self.__timings[metric]["p95"],
            p99 = self.__timings[metric]["p99"],
            stdev = self.__timings[metric]["stdev"],
            last = self.__timings[metric]["last"],
            samples = len(self.__timings[metric]["acc"]),
            total = self.__timings[metric]["total"],
            name = metric
        )

    @contextmanager
    def profile(self, metric: str):
        """
        Profile piece of code.
        
        Parameters
        ----------
        metric
            Metric name to profile
        """

        if metric not in self.__timings:
            self.__timings[metric] = {
                "acc": [],
                "avg": 0.0,
                "min": 0.0,
                "max": 0.0,
                "p95": 0.0,
                "p99": 0.0,
                "last": 0.0,
                "stdev": 0.0
            }

        start = perf_counter()
        
        try:
            yield None

        finally:
            elapsed = perf_counter() - start
            self._accumulate(metric, elapsed)

    def _accumulate(self, metric: str, value: float) -> None:
        """
        Accumulate metric timing.
        
        Parameters
        ----------
        metric
            Metric name to accumulate.
        value
            Timing value to accumulate.
        """

        acc = self.__timings[metric]["acc"]
        acc.append(value)

        if self.max_samples is not None:
            # The reason for the while loop is here that, if max_samples is
            # changed during profiling, there is a chance that the accumulated
            # values will never catch up with a single if check.
            while len(acc) > self.max_samples:
                acc.pop(0)

        s = sum(acc)
        n = len(acc)

        if n < 2:
            s_stdev = 0.0
        else:
            s_stdev = stdev(acc)

        self.__timings[metric]["total"] = s
        self.__timings[metric]["avg"] = s / n
        self.__timings[metric]["min"] = min(acc)
        self.__timings[metric]["max"] = max(acc)
        self.__timings[metric]["p95"] = percentile(acc, 95.0)
        self.__timings[metric]["p99"] = percentile(acc, 99.0)
        self.__timings[metric]["last"] = value
        self.__timings[metric]["stdev"] = s_stdev


__all__ = (
    "__version__",
    "percentile",
    "MetricSummary",
    "Profiler"
)