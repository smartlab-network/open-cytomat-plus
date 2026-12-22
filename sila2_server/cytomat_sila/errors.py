"""Exception hierarchy for the Cytomat adapter.

Each class corresponds 1:1 to a SiLA 2 DefinedExecutionError in
``feature_definitions/CytomatPlateHotel.sila.xml`` so the (generated) feature
implementation layer only has to do a mechanical translation:

    except CytomatError as e:
        raise <GeneratedError>(message=str(e), ...) from e
"""

from __future__ import annotations


class CytomatError(Exception):
    """Base class - never raised directly (mapped to a generic error)."""

    #: hexadecimal PSS error code ('er XX' response / ch:be value) if known
    pss_code: str | None = None


class DeviceBusyError(CytomatError):
    """PSS rejected the telegram with 'er 01' (device still busy)."""


class InvalidTelegramError(CytomatError):
    """'er 03' telegram structure or 'er 04' parameter error."""


class UnknownCommandError(CytomatError):
    """'er 02' - command unknown to the firmware."""


class UnknownSlotError(CytomatError):
    """'er 05' - slot number not configured/known on this unit."""


class InvalidStateError(CytomatError):
    """'er 11'/'er 12'/'er 21'/'er 22' - wrong handler position, shovel state."""


class TransferStationEmptyError(CytomatError):
    """'er 31'."""


class TransferStationOccupiedError(CytomatError):
    """'er 32'."""


class TransferStationNotInPositionError(CytomatError):
    """'er 33'."""


class DoorError(CytomatError):
    """'er 41'/'er 42' - lift door not configured/not open."""


class NotAuthorizedError(CytomatError):
    """'er 51'/'er 52' - internal memory / password."""


class SerialTimeoutError(CytomatError):
    """No CR-terminated answer within the serial timeout."""


class ProcedureTimeoutError(CytomatError):
    """The device stayed busy longer than the configured timeout."""


class PlateNotReturnedError(CytomatError):
    """A picked plate could not be put back (shovel still occupied)."""


class SlotOccupiedError(CytomatError):
    """Software-side guard: the booking ledger says the slot is occupied.

    The PSS itself has no 'slot occupied' error - it would force the plate in.
    """


PSS_ERROR_CODES: dict[str, type[CytomatError]] = {
    "01": DeviceBusyError,
    "02": UnknownCommandError,
    "03": InvalidTelegramError,
    "04": InvalidTelegramError,
    "05": UnknownSlotError,
    "11": InvalidStateError,
    "12": InvalidStateError,
    "21": InvalidStateError,
    "22": InvalidStateError,
    "31": TransferStationEmptyError,
    "32": TransferStationOccupiedError,
    "33": TransferStationNotInPositionError,
    "41": DoorError,
    "42": DoorError,
    "51": NotAuthorizedError,
    "52": NotAuthorizedError,
}


def from_response(response: str) -> CytomatError:
    """Translate an 'er XX' telegram response into the matching exception."""
    parts = response.split()
    code = parts[1] if len(parts) > 1 else ""
    cls = PSS_ERROR_CODES.get(code)
    if cls is None:
        err = CytomatError(f"device rejected command: {response!r}")
    else:
        err = cls(f"device rejected command: {response!r}")
    err.pss_code = code or None
    return err
