from datetime import datetime, timedelta

def window(start, lead, duration):
    return start-timedelta(minutes=lead), start+timedelta(minutes=duration)

def blocked(now, start, lead, duration, budget=0):
    a,b=window(start,lead,duration)
    return now < b and now+timedelta(seconds=budget)>=a

def uncertain_window(now, anchor, lead=40, duration=10, budget=0):
    """Return current/upcoming unsafe interval from last confirmed emission start.
    Without new observations the uncertainty expands; overlapping windows never reopen.
    """
    if now < anchor:
        raise ValueError('Время последнего выброса находится в будущем')
    for n in range(1, 5):
        a=anchor+timedelta(hours=3*n, minutes=-lead)
        b=anchor+timedelta(hours=4*n, minutes=duration)
        next_a=anchor+timedelta(hours=3*(n+1), minutes=-lead)
        if now < b or b >= next_a:
            if now+timedelta(seconds=budget) >= a:
                return a, None if b >= next_a else b
            return None
    return None
