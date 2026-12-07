"""carpmh: metaheurísticas híbridas con aprendizaje por refuerzo para CARP."""

__version__ = "0.4.1"

from .instancia import Instancia, leer_dat, desde_aristas
from .solucion import Evaluador, Solucion, verificar
from .memetico import Parametros, resolver
from .selectores import SELECTORES

__all__ = ["__version__", "Instancia", "leer_dat", "desde_aristas", "Evaluador", "Solucion", "verificar",
           "Parametros", "resolver", "SELECTORES"]
