"""Puts the Harness Slides bundle's tools (gcloud, pdftoppm, pdftotext) within reach.

A brand shortcut starts this runtime's own interpreter directly, so none of the bundle's wrappers has set PATH.
Importing this module adds the bundle's bin folder at the end of PATH: the person's own tools are still found first,
and a Mac with no Homebrew finds the bundled ones. Without a bundle it changes nothing."""
from __future__ import annotations
import os,sys
from pathlib import Path

USUAL='Library/Application Support/Harness Slides Bundle'
NEED_POPPLER=('The Harness Slides macOS zip includes Poppler: run its install.sh (again, if it is already installed). '
              'Without the zip, install Poppler (brew install poppler). Do not add packages to the private Python environment; the next update removes them.')


def with_bundle(path,prefix=None,home=None):
    """path with the bundle's bin at its end: the bundle this Python came from (<bundle>/vendor/python), else the usual place."""
    prefix=Path(prefix or sys.base_prefix);places=[]
    if prefix.parts[-2:]==('vendor','python'):places.append(prefix.parents[1])
    try:places.append(Path(home or Path.home())/USUAL)
    except RuntimeError:pass
    for place in places:
        tools=str(place/'bin')
        if (place/'bundle.json').is_file() and os.path.isdir(tools):
            parts=[p for p in (path or os.defpath).split(os.pathsep) if p]
            return os.pathsep.join(parts if tools in parts else [*parts,tools])
    return path


_path=with_bundle(os.environ.get('PATH',''))
if _path:os.environ['PATH']=_path
