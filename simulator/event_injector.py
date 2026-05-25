import uuid

class Event:
    """
    Represents a dynamic event in the logistics simulation.
    Supported types:
    - TRAFFIC_JAM: delays travel between two locations by a multiplier.
    - ORDER_CANCEL: cancels a customer order (node is skipped).
    - RUSH_ORDER: inserts a new customer node with a tight time window and a new package.
    """
    def __init__(self, trigger_time: float, event_type: str, data: dict):
        self.id = str(uuid.uuid4())[:8]
        self.trigger_time = trigger_time
        self.event_type = event_type.upper()  # 'TRAFFIC_JAM', 'ORDER_CANCEL', 'RUSH_ORDER'
        self.data = data

    def __repr__(self):
        return f"[Event {self.id} | {self.event_type} at t={self.trigger_time:.1f}]"
