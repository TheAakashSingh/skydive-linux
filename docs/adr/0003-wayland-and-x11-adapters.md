# ADR 0003: Separate Wayland and X11 adapters
- Status: Accepted
- Decision: Wayland and X11 are separate backends behind a shared desktop interface.
- Context: Wayland portals/accessibility differ from X11 global desktop access.
- Consequences: No universal PyAutoGUI assumption; use portals and AT-SPI where supported.