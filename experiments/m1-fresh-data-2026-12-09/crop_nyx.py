"""Verify the full SDRBench file, then take the preselected z=192:288 slab."""
import hashlib
from pathlib import Path

data = Path("data")
source = data / "baryon_density.f32"
partial = data / (source.name + ".partial")
expected = "352856560d319c207622662484d358bce2198282de4a50c7d5963b97a4f2986d"
def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for part in iter(lambda: file.read(4 * 1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest()

input_file = source if source.exists() else partial
if input_file.stat().st_size != 536870912 or checksum(input_file) != expected:
    raise SystemExit("Nyx download is incomplete or did not match the published SHA-256")
print(f"Verified SHA-256 {expected} for full 512×512×512 Nyx field")
if input_file == partial:
    partial.rename(source)
crop = data / "nyx_baryon_z192_288.f32"
with source.open("rb") as full, crop.open("xb") as sample:
    z_slice_bytes = 512 * 512 * 4
    full.seek(192 * z_slice_bytes)
    for _ in range(96):
        sample.write(full.read(z_slice_bytes))
if crop.stat().st_size != 96 * z_slice_bytes:
    raise SystemExit("Wrong Nyx validation window size")
print(f"SHA-256 {checksum(crop)} for z in [192, 288), x/y in [0,512)")
with (data / "nyx_crop.sha256").open("x") as manifest:
    manifest.write(f"{checksum(crop)}  {crop.name}\n")
