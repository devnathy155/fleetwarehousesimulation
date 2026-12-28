"""Charging-dock reservation model for the warehouse simulation."""

from warehouse_sim.enums import CellType
from warehouse_sim.grid import GridCell


class ChargingDock:
    """A charging-dock location with one protected reservation owner.

    This class models reservation ownership only. Battery charging, robot
    navigation and fault recovery belong to later simulation components.
    """

    __slots__ = ("_location", "_reserved_by")

    def __init__(self, location: GridCell) -> None:
        if not isinstance(location, GridCell):
            raise TypeError("location must be a GridCell")
        if location.cell_type is not CellType.CHARGING_DOCK:
            raise ValueError("location must have CellType.CHARGING_DOCK")

        self._location = location
        self._reserved_by: str | None = None

    @property
    def location(self) -> GridCell:
        """Return the immutable GridCell occupied by this dock."""
        return self._location

    @property
    def reserved_by(self) -> str | None:
        """Return the current reservation owner, if one exists."""
        return self._reserved_by

    def is_available(self) -> bool:
        """Return whether the dock has no active reservation."""
        return self._reserved_by is None

    def reserve(self, robot_id: str) -> None:
        """Reserve the dock for one valid robot identifier.

        A repeated reservation by the same robot is rejected rather than
        silently changing state. A different owner is also rejected.
        """
        self._validate_robot_id(robot_id)
        if not self.is_available():
            raise ValueError(
                f"charging dock is already reserved by {self._reserved_by}"
            )
        self._reserved_by = robot_id

    def release(self, robot_id: str) -> None:
        """Release the dock only when ``robot_id`` owns its reservation."""
        self._validate_robot_id(robot_id)
        if self.is_available():
            raise ValueError("charging dock is not reserved")
        if self._reserved_by != robot_id:
            raise ValueError("robot does not own the charging-dock reservation")
        self._reserved_by = None

    @staticmethod
    def _validate_robot_id(robot_id: str) -> None:
        """Validate the minimal identifier contract without inventing a format."""
        if not isinstance(robot_id, str):
            raise TypeError("robot_id must be a string")
        if not robot_id.strip():
            raise ValueError("robot_id must not be empty")

    def __repr__(self) -> str:
        """Return a concise diagnostic representation."""
        return (
            f"ChargingDock(location={self.location.get_position()}, "
            f"reserved_by={self.reserved_by!r})"
        )

