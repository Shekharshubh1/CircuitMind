The preferred-value search evaluates nominal E12 or E24 component combinations. The error limit describes relative deviation from the design target. It does not include manufacturing tolerances, temperature drift or parasitic components.

The ngspice check compares the chosen circuit against its analytical response on the same grid. A match verifies agreement of the models under their assumptions. It cannot guarantee that a physical build will behave identically.

The fault finder ranks single-component changes using normalized measurement errors. If several candidates fit, the next suggested measurement is the unused reading that best separates plausible pairs. The displayed weights compare the modelled hypotheses only.
