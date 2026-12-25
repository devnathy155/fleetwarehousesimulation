"""Controlled vocabulary used by the warehouse simulation domain."""

from enum import Enum


class CellType(str, Enum):
    """The physical role of a cell in the warehouse grid."""

    FLOOR = "floor"
    SHELF = "shelf"
    CHARGING_DOCK = "charging_dock"
    NARROW_AISLE = "narrow_aisle"
    BLOCKED = "blocked"


class RobotStatus(str, Enum):
    """The operational state of a robot."""

    IDLE = "idle"
    PICKING = "picking"
    DELIVERING = "delivering"
    WAITING = "waiting"
    SEEKING_CHARGE = "seeking_charge"
    CHARGING = "charging"
    FAULTED = "faulted"


class OrderStatus(str, Enum):
    """The lifecycle state of an order."""

    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    DELIVERED = "delivered"


class LoadSize(str, Enum):
    """The supported order load categories."""

    SMALL = "small"
    LARGE = "large"

