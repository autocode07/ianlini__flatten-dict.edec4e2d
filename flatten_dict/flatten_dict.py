from collections import Mapping

import six

from .reducer import tuple_reducer, path_reducer, underscore_reducer
from .splitter import tuple_splitter, path_splitter, underscore_splitter


REDUCER_DICT = {
    'tuple': tuple_reducer,
    'path': path_reducer,
    'underscore': underscore_reducer,
}

SPLITTER_DICT = {
    'tuple': tuple_splitter,
    'path': path_splitter,
    'underscore': underscore_splitter,
}


def flatten(d, reducer='tuple', inverse=False, enumerate_types=()):
    """Flatten `Mapping` object.

    Parameters
    ----------
    d : dict-like object
        The dict that will be flattened.
    reducer : {'tuple', 'path', 'underscore', Callable}
        The key joining method. If a `Callable` is given, the `Callable` will be
        used to reduce.
        'tuple': The resulting key will be tuple of the original keys.
        'path': Use `os.path.join` to join keys.
        'underscore': Use underscores to join keys.
    inverse : bool
        Whether you want invert the resulting key and value.
    enumerate_types : Sequence[type]
        Flatten these types using `enumerate`.
        For example, if we set `enumerate_types` to ``(list,)``,
        `list` indices become keys: ``{'a': ['b', 'c']}`` -> ``{('a', 0): 'b', ('a', 1): 'c'}``.

    Returns
    -------
    flat_dict : dict
    """
    import os
    from collections.abc import Mapping
    
    def _flatten_recursive(obj, parent_key=(), separator=reducer):
        items = []
        
        if isinstance(obj, Mapping):
            # Handle dictionary-like objects
            for key, value in obj.items():
                new_key = parent_key + (key,) if parent_key else (key,)
                items.extend(_flatten_recursive(value, new_key, separator).items())
        elif isinstance(obj, enumerate_types):
            # Handle enumerable types (like lists)
            for i, value in enumerate(obj):
                new_key = parent_key + (i,) if parent_key else (i,)
                items.extend(_flatten_recursive(value, new_key, separator).items())
        else:
            # Base case: not a nested structure
            return {parent_key: obj}
        
        return dict(items)
    
    # Get the flattened dictionary with tuple keys
    flat_dict = _flatten_recursive(d)
    
    # Apply the reducer to transform keys
    result = {}
    for key, value in flat_dict.items():
        if callable(reducer):
            # Custom reducer function
            reduced_key = reducer(key)
        elif reducer == 'tuple':
            # Keep as tuple
            reduced_key = key
        elif reducer == 'path':
            # Join with os.path.join
            reduced_key = os.path.join(*map(str, key)) if key else ''
        elif reducer == 'underscore':
            # Join with underscores
            reduced_key = '_'.join(map(str, key)) if key else ''
        else:
            # Default to tuple if unknown reducer
            reduced_key = key
        
        if inverse:
            # Swap key and value
            result[value] = reduced_key
        else:
            result[reduced_key] = value
    
    return result


def nested_set_dict(d, keys, value):
    """Set a value to a sequence of nested keys

    Parameters
    ----------
    d : Mapping
    keys : Sequence[str]
    value : Any
    """
    assert keys
    key = keys[0]
    if len(keys) == 1:
        if key in d:
            raise ValueError("duplicated key '{}'".format(key))
        d[key] = value
        return
    d = d.setdefault(key, {})
    nested_set_dict(d, keys[1:], value)


def unflatten(d, splitter='tuple', inverse=False):
    """Unflatten dict-like object.

    Parameters
    ----------
    d : dict-like object
        The dict that will be unflattened.
    splitter : {'tuple', 'path', 'underscore', Callable}
        The key splitting method. If a Callable is given, the Callable will be
        used to split.
        'tuple': Use each element in the tuple key as the key of the unflattened dict.
        'path': Use `pathlib.Path.parts` to split keys.
        'underscore': Use underscores to join keys.
    inverse : bool
        Whether you want to invert the key and value before flattening.

    Returns
    -------
    unflattened_dict : dict
    """
    if isinstance(splitter, str):
        splitter = SPLITTER_DICT[splitter]

    unflattened_dict = {}
    for flat_key, value in six.viewitems(d):
        if inverse:
            flat_key, value = value, flat_key
        key_tuple = splitter(flat_key)
        nested_set_dict(unflattened_dict, key_tuple, value)

    return unflattened_dict
