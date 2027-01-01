"""Edit component values inside a Proteus 9.1 project copy and read live voltages.

Proteus 9.1 keeps a placed part's value in two halves of the ``.pdsprj`` zip:

* ``ROOT.DSN`` — the ``COMPONENT VALUE`` text block of the schematic record;
* ``ROOT.CDB`` — the value record chain (this is what netlist compilation and
  simulation read, so editing only DSN leaves the simulation unchanged).

Both halves are updated together here, shifting absolute DSN pointers the same way
``Schematic._insert`` does. Always operate on a copy, never on the pristine repo file.
"""

from __future__ import annotations

import dataclasses
import re
import struct
from pathlib import Path

from pds9_automatic_api import Session
from pds9_automatic_api.project import ComponentIndex, ProjectContainer, Schematic
from pds9_automatic_api.project.cdb import _build_value
from pds9_automatic_api.project.dsn import find_junctions

_VOLT = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:u|m|k|M|n|p)?V|[+-]?\d+(?:\.\d+)?)$", re.I)


def set_part_value(project: Path, ref: str, new_value: str) -> dict:
    """Set ``ref``'s component value in both ROOT.DSN and ROOT.CDB of ``project``."""
    project = Path(project)
    cont = ProjectContainer(project)
    sch = Schematic(cont.members["ROOT.DSN"])
    rec = sch.record(ref)
    old_value = rec.value

    new_blocks = [
        dataclasses.replace(b, text=new_value) if b.attr == "COMPONENT VALUE" else b
        for b in rec.blocks
    ]
    old_bytes = rec.serialize()
    new_rec = dataclasses.replace(rec, blocks=new_blocks, pin_slots=list(rec.pin_slots))
    start = rec.offset
    end = start + len(old_bytes)
    if bytes(sch._data[start:end]) != old_bytes:
        raise RuntimeError(f"{ref}: record span in {project.name} is not contiguous")

    delta = len(new_rec.serialize()) - (end - start)
    new_rec.pin_slots = [s + delta if s >= end else s for s in rec.pin_slots]
    new_bytes = new_rec.serialize()

    # Capture sheet-table target fields and shift pointer-bearing fields in place first.
    values, positions = sch._targets()
    for other in sch.records():
        if other is None or other.offset == start:
            continue
        for index, slot in enumerate(other.pin_slots):
            if slot >= end:
                sch.set_pin_slot(other, index, slot + delta)
    for terminal in sch.terminals():
        if terminal.link >= end:
            sch.set_terminal_link(terminal, terminal.link + delta)

    junc_updates: list[tuple[int, int]] = []
    for junction in find_junctions(bytes(sch._data)):
        for field_offset, ref_off in zip(junction.fields, junction.refs):
            if ref_off and ref_off >= end:
                new_pos = field_offset + delta if field_offset >= end else field_offset
                junc_updates.append((new_pos, ref_off + delta))

    sch._data[start:end] = new_bytes
    for target, position in zip(values, positions):
        new_pos = position + delta if position >= end else position
        new_target = target + delta if target >= end else target
        struct.pack_into("<I", sch._data, new_pos, new_target)
    for pos, val in junc_updates:
        struct.pack_into("<I", sch._data, pos, val)
    sch._node_wire_cache = None
    sch._refresh()
    if sch.record(ref).value != new_value:
        raise RuntimeError(f"{ref}: failed to update DSN value block")
    cont.members["ROOT.DSN"] = sch.bytes()

    # CDB value records: walk once and rewrite every value record for this ref.
    raw = cont.members["ROOT.CDB"]
    out = bytearray()
    prev = 0
    hit = 0
    for vr in ComponentIndex(raw).values:
        if vr.ref == ref:
            replacement = _build_value(
                vr.ref, new_value, vr.subcircuit, vr.package, vr.blob, vr.next_ordinal
            )
            out += raw[prev:vr.offset] + replacement
            prev = vr.end
            hit += 1
    out += raw[prev:]
    if not hit:
        raise RuntimeError(f"{ref}: no CDB value record found in {project.name}")
    cont.members["ROOT.CDB"] = bytes(out)
    cont.save(overwrite=True)
    return {"ref": ref, "old": old_value, "new": new_value, "cdb_records_updated": hit}


def read_voltages(session: Session) -> dict:
    """Pause briefly if needed and return terminal voltages per component.

    Returns ``{"meters": {"<index>": "<V>"}, "parts": {ref: {pin: voltage}}}`` from
    Proteus's live operating-point readout (not from the static READOUT label).
    """
    op = session.interactive().operating_point()
    meters: dict[str, str] = {}
    parts: dict[str, dict[str, str]] = {}
    seen_meter = 0
    for ref in op.refs():
        if ref.endswith("_VP1") or ref.startswith("SYSTEMS"):
            continue
        lines = [ln.strip() for ln in op.text(ref).splitlines()[1:] if ln.strip()]
        pins: dict[str, str] = {}
        for line in lines:
            cols = re.split(r"\s{2,}", line)
            if len(cols) == 1 and " " in line:
                cols = line.split()
            if len(cols) >= 2 and _VOLT.match(cols[-1]):
                pins[" ".join(cols[:-1])] = cols[-1]
        if not pins:
            continue
        if "VOLTMETER" in ref:
            seen_meter += 1
            meters[f"VM{seen_meter}"] = pins.get("+", next(iter(pins.values())))
        else:
            parts[ref] = pins
    return {"meters": meters, "parts": parts}
