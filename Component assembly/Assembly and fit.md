# Fitted AI Buddy assembly

Open **AI Buddy - fitted assembly.FCStd** to inspect the individual components. Select the front or rear shell in the tree and press Space to see inside. Each part has a Module property. The STEP file shares the assembly coordinates. The five STLs use individual print orientations and millimetres.

## Assembly sequence

1. Dry-fit the OLED behind the reducing bezel. Seat the glass in the pocket and fasten the PCB to the two diagonal posts with M1.6 × 4 screws.
2. Fit the OV2640 through the tray's lens ledge from inside. Secure the sensor package to the ledge with small dabs of electronics-compatible adhesive at its corners. Keep the lens and ribbon clear. Route the short flex to the ESP32-CAM connector and close the latch. Seat the ESP32-CAM with its LED facing the separate flash tunnel, then plug in the USB programmer. Close the lid with two M2 × 6 screws. Use a second pair of M2 × 6 screws through the tray flanges to attach it to the front head. Opening the shell exposes the cartridge for service.
3. Seat the speaker rim against the front baffle. Use a thin compliant strip under the keeper to take up the modeled 0.10 mm axial gap. Fasten the keeper with two M2 × 6 screws. Mount the amplifier on its two pillars and the servo under its two supports, each with two M2 × 6 screws. The horn fits beneath the fixed collar.
4. Seat the microphone board in the rear crown rails, with its acoustic gasket aligned to the crown port. Attach the DevKit to the four rear lands using 0.5 mm insulating adhesive pads. Seat the power board in its floor sockets, fit its M2 × 6 screw, and install the USB-C inlet on its two M2 × 6 pillars. The separate status LED faces inward for service.
5. Route and secure the actual harness before closing the shell. Close the halves with four M2 × 6 screws through the rear wells. Apply the four rubber feet. The external supply and USB cable connect at the rear inlet.

## Dimensions to confirm on the purchased hardware

| Feature | CAD assumption |
|---|---|
| Enclosure | 110 × 90 × 138 mm, plus 2.2 mm rubber feet |
| ESP32-CAM / USB base | 40.5 × 27 mm / 40 × 27 mm board outlines, 1.6 mm PCB thickness, two eight-pin rows on 2.54 mm pitch |
| Camera stack | 11.9 mm between the two boards' forward PCB faces, provisional connector engagement and USB receptacle position |
| Optics | 9 mm shell lens opening, 4.6 mm flash opening, flash center 12 mm to the right and 10.6 mm below the lens axis |
| Camera flex | 16.32 mm modeled centerline from connector to sensor. Verify available free length, folding direction and bend radius |
| OLED | 27.4 × 27.8 mm reference PCB and a 23 × 13 mm bezel aperture |
| Speaker | 40.9 mm reference rim diameter. Check basket taper, terminal lugs and keeper contact on the actual frame |
| Cable grip | Clearance based on the earlier project's 12 × 6.3 mm plug-grip envelope. Compare with the selected cable |
| Screws | M2 clearance holes and provisional 1.7 mm diameter print pilots. Check thread formation and retention in the selected material |

The earlier fitted project supplies the reference electronics geometry. The camera boards, optical channels and supports use nominal package dimensions. Small devices and contacts are simplified, and the modeled capacitor and LED positions assume the soldered perfboard layout. Physical fit, wire slack, flash spill, focus, microphone sealing and acoustic response require a hardware trial.

The front shell's servo mounts project across the joint. Support the seam during printing. Preview support under the tray's lens and flash passages and keep both channels clear during cleanup.

The 40.5 × 27 mm camera board outline agrees with the manufacturer's module specification. The programmer, ribbon and flash registration still depend on the board variant. [Ai-Thinker ESP32-CAM product specification](https://www.hadex.cz/spec/m432c.pdf)


## CAD verification

The collision check tests the rigid modules against one another, their mounts, the fasteners and both shell halves. It reports overlap above 0.015 mm³. The thread-forming screw and pilot pairs, the two seated ribbon ends, and features belonging to the same purchased component have intentional contact. The loose passives on the perfboard are checked against one another. A separate test fits the reference USB-C plug against the modified rear wall.

Axial CAD probes pass through the lens and flash channels, the crown acoustic port, and the central speaker perforation. These checks establish an open center path. The camera's field of view and the flash illumination pattern depend on the hardware.

The export checks both shell halves, camera tray, lid and speaker keeper as single valid FreeCAD solids and reopens each exported STL to check that it is a single closed mesh. The STEP round-trip compares solid counts, and the FCStd round-trip compares the volume and module label of every fitted object.

To regenerate the assembly from this project and the neighboring **AI Buddy 3D** reference project, run **build_fitted.py** with the Python interpreter bundled with FreeCAD 1.1.
