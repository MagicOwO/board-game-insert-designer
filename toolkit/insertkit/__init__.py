"""Game-independent primitives for designing and validating physical inserts in millimetres."""

__version__ = "0.2.0"


# Keep inventory and layout usable on machines without CAD dependencies.
def __getattr__(name):
    if name == "ReviewProject":
        from .review import ReviewProject

        return ReviewProject
    raise AttributeError(name)
