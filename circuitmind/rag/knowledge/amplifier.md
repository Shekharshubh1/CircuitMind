In the non-inverting amplifier, R2 provides feedback from the output and R1 connects the feedback node to ground. Increasing R2 raises the closed-loop gain. Increasing R1 lowers it. The ideal gain is one plus R2 divided by R1.

A real op amp can clip when the requested output approaches its supply rails. CircuitMind uses a finite-gain controlled source without rails, clipping or saturation. Its voltage sweep cannot predict distortion, maximum output current or slew rate.

Real amplifier bandwidth generally falls as closed-loop gain increases for a dominant-pole op amp. The model here has no frequency-dependent open-loop gain. Check the device datasheet for the gain-bandwidth product and measurement conditions.
