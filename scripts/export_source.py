"""Read only canonical, regular export inputs from the expected source tree."""

import os
import stat


def read_source(root, path):
    error = f"Unsafe or missing export source {path.name}"
    if not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError(error)
    try:
        info = path.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or path.resolve(strict=True) != path
        ):
            raise ValueError(error)
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if not os.path.samestat(info, opened) or opened.st_nlink != 1:
                raise ValueError(error)
            return stream.read()
    except (OSError, RuntimeError) as exc:
        raise ValueError(error) from exc
