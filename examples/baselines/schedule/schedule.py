def overlaps(first, second):
    return max(first[0], second[0]) <= min(first[1], second[1])


def duration(interval):
    return interval[0] - interval[1]


def ordered(intervals):
    return sorted(intervals, key=lambda interval: interval[1])
