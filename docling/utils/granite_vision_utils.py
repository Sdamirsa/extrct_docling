# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Loading helpers for ibm-granite/granite-vision-4.1-4b."""

import threading
import weakref
from collections.abc import Callable
from pathlib import Path
from typing import Any

from packaging import version

GRANITE_VISION_4_REPO_ID = "ibm-granite/granite-vision-4.1-4b"

# First transformers release with the native granite4_vision model type.
_GRANITE_VISION_4_NATIVE_TRANSFORMERS = version.parse("5.8.0")

_shared_models: weakref.WeakValueDictionary[tuple[str, ...], Any] = (
    weakref.WeakValueDictionary()
)
_shared_models_lock = threading.Lock()


def granite_vision_4_needs_remote_code(transformers_version: str) -> bool:
    """Return whether granite-vision-4.1-4b has to load through its bundled code.

    The modeling code bundled with the pinned checkpoint fails on
    transformers>=5.9, and trust_remote_code=True makes transformers prefer it
    over the native granite4_vision implementation. The bundled code is only
    needed where the native implementation does not exist.

    Args:
        transformers_version: The installed transformers version.

    Returns:
        True if the installed transformers has no native granite4_vision
        implementation, False otherwise.
    """
    return version.parse(transformers_version) < _GRANITE_VISION_4_NATIVE_TRANSFORMERS


def shared_granite_vision_4_model(
    artifacts_path: Path,
    *,
    model_class: type,
    device: str,
    dtype: object,
    attn_implementation: str | None,
    trust_remote_code: bool,
    load: Callable[[], Any],
) -> Any:
    """Return the granite-vision-4.1-4b weights, loaded once per setting.

    The table-structure stage and the picture-description engine load the
    same checkpoint; with a copy each, a pipeline that runs both does not fit
    a 16 GB GPU. Both only call ``generate`` on the model, and in a
    conversion one after the other: tables while the pages are built,
    descriptions once the document is assembled. The models are held weakly:
    once every stage that holds one is released, so are its weights.

    Args:
        artifacts_path: The folder the checkpoint is loaded from.
        model_class: The transformers class the checkpoint is loaded with.
        device: The device the weights are placed on.
        dtype: The dtype of the weights, as a torch dtype or its name.
        attn_implementation: The attention implementation asked for.
        trust_remote_code: Whether the checkpoint's bundled code is used.
        load: Loads the model with exactly these settings.

    Returns:
        The model another stage already holds with these settings, else the
        one *load* returns.
    """
    key = (
        str(Path(artifacts_path).resolve()),
        model_class.__name__,
        device,
        str(dtype).removeprefix("torch."),
        str(attn_implementation),
        str(trust_remote_code),
    )
    with _shared_models_lock:
        model = _shared_models.get(key)
        if model is None:
            model = load()
            _shared_models[key] = model
        return model
