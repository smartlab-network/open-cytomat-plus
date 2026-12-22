"""SiLA 2 adapter layer for the open-cytomat-plus Cytomat driver.

The package is split so the SiLA servicer layer (generated code + feature
implementations) is isolated from the hardware adapter:

    transport.py  -- raw serial (or simulated) telegram link, thread-safe
    adapter.py    -- CytomatDevice: high-level, driver-agnostic operations
    errors.py     -- exception hierarchy used for SiLA Defined Execution Errors
    config.py     -- configuration loading (no hardcoded ports)

Nothing in this package imports `sila2`; it can be unit-tested offline.
"""

__version__ = "0.1.0"
