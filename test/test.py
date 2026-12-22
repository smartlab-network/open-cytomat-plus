import sys
import time

sys.path.insert(0, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from cytomat.parameters import Parameters
from cytomat_plus.cytomat_plus import CytomatPlus

CYCLES = 5
PAUSE_SECONDS = 2  # pause between open and close so the door can fully move

params = Parameters()
params.load()

cy = CytomatPlus(params.COM_port)
plate_handler = cy.plate_handler

for i in range(1, CYCLES + 1):
    print(f"[{i}/{CYCLES}] opening transfer door ...")
    cy.execute(lambda: plate_handler.open_transfer_door())

    time.sleep(PAUSE_SECONDS)

    print(f"[{i}/{CYCLES}] closing transfer door ...")
    cy.execute(lambda: plate_handler.close_transfer_door())

    time.sleep(PAUSE_SECONDS)

print(f"done: door opened and closed {CYCLES} times")
