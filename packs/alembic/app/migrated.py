"""Run the migrated application without automatic table creation."""

from . import migration_metadata as migration_metadata
from .foundation import build

app = build(initialize_schema=False)
