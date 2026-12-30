"""The process that makes maps and draws previews for the window.

Making a map keeps Python busy for many seconds.  In a thread it would hold up
the window, so it happens in a process of its own, started once and kept.

Jobs: ``("generate", number, config, game folder, path, seed)`` and
``("render", path, level, side)``.  Every answer is a tuple whose first word
tells what it is.
"""

from __future__ import annotations

from . import h4map, preview
from .data import FEW_MAPS, GameMapsError, load_or_scan_catalog
from .generator import generate
from .i18n import tr
from .knowledge import load_knowledge
from .paths import app_data_dir
from .validate import validate_map


def serve(jobs, answers) -> None:
    loaded, catalog, knowledge = None, None, None
    drawn, data = None, None
    while (job := jobs.get()) is not None:
        try:
            if job[0] == "generate":
                _, number, config, game, path, seed = job
                # Read again while the game may still be under repair.
                if game != loaded or catalog.maps_scanned < FEW_MAPS:
                    loaded = None
                    catalog = load_or_scan_catalog(
                        game, app_data_dir(),
                        progress=lambda a, b, n: answers.put(("catalog", a, b)))
                    knowledge = load_knowledge(
                        game, app_data_dir(),
                        progress=lambda a, b, n: answers.put(("knowledge", a, b)))
                    loaded = game
                result = generate(
                    config, game_dir=game, output_path=path, app_data_dir=app_data_dir(),
                    seed=seed, catalog=catalog, knowledge=knowledge,
                    progress=lambda stage, a, b: answers.put(("progress", stage, a, b)))
                answers.put(("done", number, result, validate_map(path)))
            else:
                _, path, level, side = job
                if path != drawn:
                    drawn, data = path, h4map.parse(path)
                rows = preview.render_rows(data, level, side, knowledge.shapes if knowledge else None)
                answers.put(("rows", path, level, side,
                             " ".join("{" + " ".join(r) + "}" for r in rows)))
        except Exception as exc:                  # noqa: BLE001 - shown in the window
            if job[0] == "generate":
                text = tr(job[2].language, "game_maps") if isinstance(exc, GameMapsError) else str(exc)
                answers.put(("error", job[1], text or type(exc).__name__))
            else:
                answers.put(("no rows", str(exc)))
