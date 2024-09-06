import sys
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from cytomat_plus.cytomat_plus import CytomatPlus
#from cytomat_plus.plate_handler_plus import PlateHandlerPlus



cy = CytomatPlus("COM17")
print(cy.overview_status.busy)
#cy.plate_handler.initialize()


#cy.execute(cy.plate_handler.reset_handler_position())

#cy.execute(cy.plate_handler.leave_lid_at_holder())
#cy.execute(cy.plate_handler.rotate_handler_to_slot(10))
#cy.execute(cy.plate_handler.test2(8))
#cy.execute(cy.plate_handler.test())
#cy.execute(cy.plate_handler.pipet_station(5, 9, 15))

cy.execute(lambda: cy.plate_handler.move_handler_above_slot_height(2))