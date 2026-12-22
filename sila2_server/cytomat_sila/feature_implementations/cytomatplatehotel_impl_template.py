"""TEMPLATE - wire the generated CytomatPlateHotel feature to the adapter.

This file is intentionally NOT imported automatically. After generating the
package (see ../README.md), copy this class into the generated
``cytomat_plate_hotel/feature_implementations/cytomat_plate_hotel_impl.py``
and adapt the imports/response classes to the generated names.

The generated base class is produced by ``sila2-codegen new-package``
(verified CLI: sila2.code_generator.__main__ in sila2 0.12.2), e.g.:

    sila2-codegen new-package feature_definitions/CytomatPlateHotel.sila.xml \
        -n cytomat_plate_hotel -o build

Conventions verified in sila2-cytomat-plus: implementations subclass the
generated ``...Base``, commands are methods named after the command with a
``metadata: MetadataDict`` keyword, and operations are delegated to a driver
object injected via the parent server.
"""

from sila2.server import MetadataDict

from cytomat_sila.adapter import CytomatDevice
from cytomat_sila.errors import (
    CytomatError, DeviceBusyError, InvalidStateError, PlateNotReturnedError,
    ProcedureTimeoutError, SerialTimeoutError, SlotOccupiedError,
    TransferStationEmptyError, TransferStationOccupiedError, UnknownSlotError,
)

try:  # generated after running sila2-codegen
    from cytomat_plate_hotel.generated.cytomatplatehotel.cytomatplatehotel_base import (
        CytomatPlateHotelBase,
    )
except ImportError as exc:  # pragma: no cover - requires the generated package
    raise RuntimeError(
        "Generated SiLA package not found - run sila2-codegen first "
        "(see sila2_server/README.md)" ) from exc


def translate_error(exc: CytomatError):
    """Map adapter exceptions to the generated DefinedExecutionError classes.

    NOTE: the exact generated error class names follow the FDL identifiers,
    e.g. ``DeviceBusy``, ``UnknownSlot``, ``SlotOccupied``. Adjust the import
    list to the generated ``..._errors.py`` module after generation.
    """
    from cytomat_plate_hotel.generated.cytomatplatehotel import (
        CommandRejected, DeviceBusy, InvalidDeviceState, PlateNotReturned,
        ProcedureTimeout, SerialCommunicationError, ShovelOccupied,
        SlotOccupied, TransferStationEmpty, TransferStationOccupied,
        UnknownSlot,
    )

    mapping = [
        (DeviceBusyError, DeviceBusy),
        (InvalidStateError, InvalidDeviceState),
        (UnknownSlotError, UnknownSlot),
        (SlotOccupiedError, SlotOccupied),
        (TransferStationEmptyError, TransferStationEmpty),
        (TransferStationOccupiedError, TransferStationOccupied),
        (PlateNotReturnedError, PlateNotReturned),
        (ProcedureTimeoutError, ProcedureTimeout),
        (SerialTimeoutError, SerialCommunicationError),
        (CytomatError, CommandRejected),
    ]
    for adapter_error, sila_error in mapping:
        if isinstance(exc, adapter_error):
            return sila_error(str(exc))
    return CommandRejected(str(exc))


class CytomatPlateHotelImpl(CytomatPlateHotelBase):
    """Template implementation - see module docstring."""

    def __init__(self, parent_server):
        super().__init__(parent_server)
        self.device: CytomatDevice = parent_server.device  # injected in server.py

    # -- commands ---------------------------------------------------------------
    def Initialize(self, *, metadata: MetadataDict):
        try:
            self.device.initialize()
        except CytomatError as exc:
            raise translate_error(exc) from exc

    def ResetErrors(self, *, metadata: MetadataDict):
        try:
            return self.ResetErrors_Responses(ErrorCode=self.device.reset_errors())
        except CytomatError as exc:
            raise translate_error(exc) from exc

    def StoreTransferPlateToSlot(self, Slot: int, PlateID: str, *, metadata: MetadataDict):
        try:
            stored = self.device.store_transfer_plate(Slot, PlateID)
            return self.StoreTransferPlateToSlot_Responses(StoredPlateID=stored)
        except CytomatError as exc:
            raise translate_error(exc) from exc

    def EjectSlotToTransfer(self, Slot: int, *, metadata: MetadataDict):
        try:
            self.device.eject_slot_to_transfer(Slot)
        except CytomatError as exc:
            raise translate_error(exc) from exc

    def ProbeSlot(self, Slot: int, *, metadata: MetadataDict):
        try:
            occupied, plate_id = self.device.probe_slot_occupancy(Slot)
            return self.ProbeSlot_Responses(Occupied=occupied, PlateID=plate_id or "")
        except CytomatError as exc:
            raise translate_error(exc) from exc

    # Inventory is observable: return an iterator and yield intermediate
    # responses with self.Inventory_IntermediateResponses(...). See the
    # generated base for the exact class names after code generation.

    # -- properties ---------------------------------------------------------------
    def get_Status(self, *, metadata: MetadataDict) -> str:
        return self.device.status().raw

    def get_Busy(self, *, metadata: MetadataDict) -> bool:
        return not self.device.status().idle

    def get_ErrorState(self, *, metadata: MetadataDict) -> str:
        try:
            return str(self.device.error_code())
        except Exception:
            return ""
