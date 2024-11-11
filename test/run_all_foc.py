from ..src.cytomat_plus.cytomat_plus import CytomatPlus
cytomat = CytomatPlus()

db = cytomat.db()
plate_handler = cytomat.plate_handler()


data_rows: dict = db.get_usable_rows(role=0)

for  data in data_rows:
    slot = data[0]
    plate = data[2]
    try:
        cytomat.execute(plate_handler.get_plate_do_measurement_bring_back_plate(slot_a = slot, plate = plate))
        
    except Exception as e:
        print(f'execute canceled due to: {e}')