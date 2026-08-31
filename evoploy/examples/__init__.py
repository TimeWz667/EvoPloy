"""
Worked examples built on the ``evoploy`` framework.

Each module here is self-contained -- its game mechanics, strategies,
scenario, and (where needed) bespoke battlefield live together -- and
depends only on ``evoploy.core`` / ``evoploy.adapters``. Nothing in the
framework imports from this package; it is reference material and the
substrate for the tutorials.

- :mod:`evoploy.examples.hawk_dove` -- pairwise Hawk-Dove on a network
  (generic ``Scenario``/``Environment``/``Arbiter`` contract)
- :mod:`evoploy.examples.sir` -- SIR vaccination on a lattice, with a
  bespoke ``SIRBattlefield`` for the multi-step epidemic
- :mod:`evoploy.examples.epidemic` -- a minimal shared-resource scenario,
  a template for writing your own
"""
