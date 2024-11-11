from cytomat.parameters import Parameters
from ..src.cytomat_plus.cytomat_plus import CytomatPlus

params = Parameters()

cytomat = CytomatPlus(params.COM_port)

db = cytomat.db
plate_handler = cytomat.plate_handler

data_rows: dict = db.get_usable_rows(role=0)

for data in data_rows:
    slot = data[0]
    plate = data[2]
    try:
        print(data, slot, plate)
        cytomat.execute(plate_handler.get_plate_do_measurement_bring_back_plate(slot_a = slot, plate = plate), timeout=120)

    except Exception as e:
        print(f'execute canceled due to: {e}')