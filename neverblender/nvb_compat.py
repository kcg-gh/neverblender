# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender API boundaries shared by import, export and editing tools."""
from contextlib import contextmanager

import bpy
from bpy_extras import anim_utils


class _EmptyCurves(tuple):
    """A read on an unbound or empty slot must not create animation data."""
    def find(self, data_path, *, index=0):
        return None


def channels(binding, create=False):
    """Resolve an AnimData or NLA strip using its exact bound slot."""
    if not binding or not binding.action:
        return None
    action = binding.action
    if not hasattr(action, "slots"):
        return action
    slot = binding.action_slot
    if slot is None and create:
        owner = binding.id_data
        slot = action.slots.new(owner.id_type, owner.name)
        binding.action_slot = slot
    if slot is None:
        return None
    return slot_channels(action, slot, create)


def slot_channels(action, slot, create):
    bag = anim_utils.action_get_channelbag_for_slot(action, slot)
    if bag or not create:
        return bag
    if hasattr(anim_utils, "action_ensure_channelbag_for_slot"):
        return anim_utils.action_ensure_channelbag_for_slot(action, slot)
    # Blender 4.5 has slotted actions but lacks the ensure helper.
    layer = action.layers[0] if action.layers else action.layers.new("Layer")
    strip = layer.strips[0] if layer.strips else layer.strips.new(type='KEYFRAME')
    return strip.channelbag(slot, ensure=True)


def new_channels(action, owner):
    """Initialize a fresh, still unassigned Action for armature/NLA export."""
    if not hasattr(action, "slots"):
        return action
    slot = action.slots.new(owner.id_type, owner.name)
    return slot_channels(action, slot, True)


def curves(binding):
    bag = channels(binding)
    return bag.fcurves if bag else _EmptyCurves()


def bind_new_action(binding, action):
    binding.action = action
    if hasattr(action, "slots") and len(action.slots) == 1:
        binding.action_slot = action.slots[0]


@contextmanager
def temporary_mesh(obj, depsgraph):
    mesh = obj.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    try:
        yield mesh
    finally:
        obj.to_mesh_clear()


def configure_material(mat):
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'DITHERED'
    else:
        mat.blend_method = 'HASHED'
    if hasattr(mat, "use_transparency_overlap"):
        mat.use_transparency_overlap = False
    else:
        mat.show_transparent_back = False
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
