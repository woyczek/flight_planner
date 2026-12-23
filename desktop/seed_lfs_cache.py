"""ONE-OFF: warm the cache of the Git LFS objects a shell carries WITHOUT a Git LFS download, from an application the
farm already built (the iOS simulator artifact of one named run). To be removed with its job once the cache is warm.

    python desktop/seed_lfs_cache.py <folder holding the downloaded artifact> --objects .git/lfs/objects

The artifact is untrusted data. Nothing of it is extracted by name: for each carried Git LFS file, the pointer is read
from git (the `oid sha256:` and the size), the member `App.app/public/<path>` of the application is read, and its bytes
become an object ONLY if their sha256 is that oid and their length that size. One file absent, of another size or of
another hash: the script fails and nothing is kept. The only names written are `<2 hex>/<2 hex>/<64 hex>` under the
objects folder, which must hold no object beforehand. Standard library only.
"""
import hashlib
import io
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_web  # noqa: E402

WEB_ROOT = 'App.app/public'  # where the iOS shell holds the carried site
INNER = 'SOG-Pilote-simulator.zip'  # the application, as ios.yml zips it inside its artifact
LIMIT = 256 * 1024 * 1024  # no member is read beyond the size its pointer gives; the inner archive itself is bounded


def fail(message):
    sys.exit(f'seed_lfs_cache: {message}')


def application(folder):
    """The zip of the application: INNER in the folder, or the INNER member of the folder's single file when the
    artifact was downloaded without being unpacked (then read in memory, never written to disk)."""
    names = sorted(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n)))
    if INNER in names:  # the artifact was unpacked by the download
        name = INNER
    elif len(names) == 1:  # the artifact as one archive, whatever the download named it
        name = names[0]
    else:
        fail(f'the artifact is expected as one archive, or unpacked with {INNER}; found: {", ".join(names) or "nothing"}')
    z = zipfile.ZipFile(os.path.join(folder, name))
    inner = [i for i in z.infolist() if i.filename == INNER]
    if len(inner) == 1 and not any(i.filename.startswith(WEB_ROOT + '/') for i in z.infolist()):
        if inner[0].file_size > LIMIT:
            fail(f'{INNER} is larger than expected')
        with z.open(inner[0]) as f:
            body = f.read(LIMIT + 1)
        z.close()
        if len(body) != inner[0].file_size:
            fail(f'{INNER} does not have the size the archive gives')
        return zipfile.ZipFile(io.BytesIO(body))
    return z


def main(argv):
    if len(argv) != 3 or argv[1] != '--objects':
        fail('usage: seed_lfs_cache.py <artifact folder> --objects <.git/lfs/objects>')
    folder, objects = argv[0], os.path.abspath(argv[2])
    if os.path.isdir(objects) and any(names for _base, _dirs, names in os.walk(objects)):
        fail(f'{argv[2]} already holds objects: the cache is not cold, nothing to do')
    pointers = stage_web.lfs_pointers(stage_web.lfs_blobs())
    if sum(size for _oid, size in pointers.values()) > LIMIT:
        fail('the carried Git LFS files weigh more than expected')
    partial = objects + '.seed'
    if os.path.exists(partial):
        shutil.rmtree(partial)
    os.makedirs(partial)
    bad, kept, total = [], set(), 0
    try:
        with application(folder) as z:
            members = {}
            for info in z.infolist():
                members.setdefault(info.filename, []).append(info)
            for path, (oid, size) in sorted(pointers.items()):
                found = members.get(f'{WEB_ROOT}/{path}', [])
                if len(found) != 1 or found[0].is_dir():
                    bad.append(f'{path}: {"absent from" if not found else "not a single file in"} the application')
                    continue
                if found[0].file_size != size:
                    bad.append(f'{path}: {found[0].file_size} bytes, its pointer says {size}')
                    continue
                with z.open(found[0]) as f:
                    body = f.read(size + 1)
                if len(body) != size or hashlib.sha256(body).hexdigest() != oid:
                    bad.append(f'{path}: sha256 is not the oid of its pointer')
                    continue
                if oid not in kept:  # the same image at two paths is one object
                    with open(os.path.join(partial, oid), 'wb') as f:
                        f.write(body)
                    kept.add(oid)
                    total += size
        if bad:
            fail(f'{len(bad)} of {len(pointers)} carried Git LFS file(s) refused, nothing kept:\n  ' + '\n  '.join(bad[:20]))
        for oid in sorted(kept):
            os.makedirs(os.path.join(objects, oid[:2], oid[2:4]), exist_ok=True)
            os.replace(os.path.join(partial, oid), os.path.join(objects, oid[:2], oid[2:4], oid))
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    print(f'seed_lfs_cache: {len(pointers)} carried Git LFS files, {len(kept)} objects, {total / 1e6:.1f} MB, '
          'each with the sha256 and the size of its pointer; no Git LFS download')


if __name__ == '__main__':
    main(sys.argv[1:])
